"""Prepare reviewed public sources offline. Requires pypdf; never writes the database.

Input: OCHA eth/ken archives, official IEBC rov_per_caw PDF, official KNBS
2019 Volume II PDF, Addis proclamation 72/2021 PDF and official Yeka HTML.
Source bytes and page numbers remain auditable; no invented missing units.
"""
import argparse
from collections import Counter
import hashlib
import inspect
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import zipfile


def normalized(value):
    return re.sub(r'[^\w]+','',value.casefold())


def verified_source_parent(properties,known_ids):
    for level in (3,2,1):
        code=properties.get(f'adm{level}_pcode')
        if code and 'hdx:ET:'+code in known_ids:
            return level
    return None


def parse_iebc(reader):
    rows=[]
    pattern=r'^\s*(\d{3})\s+(.+?)\s+(\d{3})\s+(.+?)\s+(\d{4})\s+(.+?)\s+([\d,]+)\s*$'
    for page_no,page in enumerate(reader.pages,1):
        for line in page.extract_text().splitlines():
            match=re.match(pattern,line)
            if match:
                values=match.groups()
                rows.append({'county_code':values[0],'county':values[1], 'constituency_code':values[2],
                    'constituency':values[3],'ward_code':values[4],'ward':values[5],'page':page_no})
            elif re.match(r'^\s*\d{3}\s',line):
                raise ValueError('Unparsed official IEBC row on page '+str(page_no))
    if {row['ward_code'] for row in rows}!={f'{i:04}' for i in range(1,1451)} or len(rows)!=1450:
        raise ValueError('IEBC register does not contain exactly 1450 unique official ward codes.')
    return rows


def parse_knbs(reader):
    codes=[];rows=[]
    for page_no,page in enumerate(reader.pages,1):
        text=page.extract_text() or ''
        if 'List of Counties and Sub-Counties' in text:
            for line in text.splitlines():
                pattern=r'^(\d{1,2})\s+(.+?)\s+(\d{3,4})\s+(.+?)\s+(\d{1,2})\s+(.+?)\s+(\d{3,4})\s+(.+)$'
                match=re.match(pattern,line)
                if match:
                    values=match.groups();codes.extend([values[:4],values[4:]])
                elif re.match(r'^\d{1,2}\s+[A-Z]',line):
                    match=re.match(r'^(\d{1,2})\s+(.+?)\s+(\d{3,4})\s+(.+)$',line)
                    if not match:raise ValueError('Unparsed KNBS source-code row.')
                    codes.append(match.groups())
        if 'Table 2.4: Distribution' not in text:
            continue
        lines=text.splitlines();pending=''
        for line in lines:
            if pending:
                line=pending+' '+line.strip();pending=''
            match=re.match(r'^( {4}| {8}| {12}| {16}| {20})(\S.+?)\s+(\d[\d,]*|-)\s+[\d,-]',line)
            if match:
                name=match[2].strip()
                if not name[0].isupper():continue
                rows.append({'depth':len(match[1])//4,'name':name.replace('\u0393\u00c7\u00d6',"'"),
                    'raw_name':name,'page':page_no})
            elif re.match(r'^ {4,20}[A-Z]',line):
                pending=line.rstrip()
        if pending:raise ValueError('Incomplete wrapped KNBS name on page '+str(page_no))
    if len({row['name'] for row in rows if row['depth']==1})!=47:
        raise ValueError('KNBS hierarchy does not cover all 47 counties.')
    return codes,rows


def parse_addis(reader):
    """Read only the Revised Name columns, not superseded 2019 names."""
    result=[]
    for page_no in range(11,17):
        glyphs=[]
        def visitor(text,cm,tm,font,size):
            if text.strip():glyphs.append((float(tm[4]),float(tm[5]),text.strip()))
        reader.pages[page_no-1].extract_text(visitor_text=visitor)
        numbers=[(x,y,t) for x,y,t in glyphs if x>300 and re.fullmatch(r'\d{1,2}',t)]
        if not numbers:continue
        column=min(x for x,y,t in numbers)
        for x,y,number in numbers:
            if abs(x-column)>20:continue
            names=[text.split()[0] for xx,yy,text in glyphs if column-70<xx<column-5 and abs(y-yy)<4
                and re.match(r'^(Arada|Lideta|Kirkos|Addis|Kolife|Kolfe|Bole|Lemi|Yeka|Gullel|Nifas|Akaki)',text)]
            if len(names)!=1:raise ValueError('Ambiguous gazette table cell.')
            result.append({'token':names[0],'number':int(number),'page':page_no})
    return result


def parse_towns(reader,county_codes,start_page):
    towns=[];unmatched=[]
    for index in range(start_page-1,len(reader.pages)):
        text=reader.pages[index].extract_text() or ''
        if 'Table 2.5: Distribution' not in text:continue
        for line in text.splitlines():
            match=re.match(r'^\s*(.+?)\s+\d[\d,]*\s+\d[\d,]*\s+\d[\d,]*',line)
            if not match:continue
            label=match[1].replace('\u0393\u00c7\u00d6',"'")
            if label=='KENYA KENYA':continue  # National total, not an urban centre.
            parts=label.split();options=[]
            for split in range(1,len(parts)):
                county=county_codes.get(normalized(' '.join(parts[split:])))
                if county:options.append((county,' '.join(parts[:split])))
            if len(options)!=1:
                cross=[]
                for split in range(1,len(parts)):
                    county_label=' '.join(parts[split:]);names=county_label.split('/')
                    codes=[county_codes.get(normalized(name)) for name in names]
                    if len(codes)>1 and all(codes):cross.append((codes,' '.join(parts[:split]),county_label))
                if len(cross)==1:
                    codes,name,county_label=cross[0]
                    towns.append({'county_codes':codes,'county_label':county_label,'name':name,'page':index+1,'cross_county':True})
                else:unmatched.append({'label':label,'page':index+1})
                continue
            code,name=options[0];towns.append({'county_code':code,'name':name,'page':index+1})
    return towns,unmatched


class YekaLinks(HTMLParser):
    def __init__(self):super().__init__();self.links=[]
    def handle_starttag(self,tag,attrs):
        href=dict(attrs).get('href','')
        if tag=='a' and re.fullmatch(r'https://www\.yekasubcity\.gov\.et/index\.php/woreda-\d+(?:-\d+)?/',href):
            self.links.append(href)


def prepare(directory):
    from pypdf import PdfReader
    records=[];sources={}
    def source(name,url):
        data=(directory/name).read_bytes()
        sources[name]={'url':url,'sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data)}
        return url
    def add(pk,parent,country,level,name,division,url,year='',kind='administrative',**extra):
        records.append({'id':pk,'parent':parent,'country':country,'level':level,'name':name,'division':division,
            'source':url,'year':year,'kind':kind,**extra})
    # Published P-code hierarchy: names and original parent IDs are retained.
    et_areas={}
    for iso,country in [('eth','ET'),('ken','KE')]:
        name=f'ocha-{iso}-current.zip'
        url=source(name,f'https://data.humdata.org/dataset/cod-ab-{iso}')
        with zipfile.ZipFile(directory/name) as archive:
            layers={}
            for member in archive.namelist():
                match=re.search(r'_admin([1-4])\.geojson$',member)
                if match:layers[int(match[1])]=json.loads(archive.read(member))['features']
            for level,features in sorted(layers.items()):
                for feature in features:
                    props=feature['properties'];pk='hdx:'+country+':'+props[f'adm{level}_pcode']
                    parent='iso3166:'+country if level==1 else 'hdx:'+country+':'+props[f'adm{level-1}_pcode']
                    title=props[f'adm{level}_name']
                    division=({'ET':{1:'Region',2:'Zone',3:'Woreda'},'KE':{1:'County',2:'Constituency'}}[country]).get(level,'Locality')
                    kind='electoral' if country=='KE' and level==2 else 'administrative'
                    extra={}
                    if country=='ET':
                        if level==1 and title in ('Addis Ababa','Dire Dawa'):division='City administration'
                        if title=='Contested':division='Contested area';kind='reference'
                        if level==2 and re.search(r'\b(special|sp\.?)(\s|$)',title,re.I):
                            division='Special zone' if re.search(r'\bzone\b',title,re.I) else 'Special administrative area'
                        if level==3 and re.search(r'\b(special|sp\.?)(\s|$)',title,re.I):division='Special woreda'
                        if level==3 and props.get('adm1_pcode')=='ET14':division='Subcity';extra['selection_parent']='hdx:ET:ET14'
                        if pk=='hdx:ET:ET1401':extra['selectable']=False
                        et_areas[pk]=feature
                    aliases=[str(v).strip() for k,v in props.items() if k.startswith(f'adm{level}_') and 'name' in k and v and str(v).strip()]
                    add(pk,parent,country,level,title,division,url,props.get('valid_on','')[:4],kind,
                        aliases=aliases,metadata={'source_properties':props,'source_file':name},**extra)
    # Official electoral codes, never spatially guessed parent associations.
    url=source('iebc-wards.pdf','https://www.iebc.or.ke/docs/rov_per_caw.pdf')
    wards=parse_iebc(PdfReader(directory/'iebc-wards.pdf'))
    source_index={record['id']:record for record in records}
    for row in wards:
        for identifier,title in [('hdx:KE:KE'+row['county_code'],row['county']),
                                 ('hdx:KE:KE'+row['county_code']+row['constituency_code'],row['constituency'])]:
            area=source_index[identifier]
            if title not in area['aliases']:area['aliases'].append(title)
            area['metadata']['electoral_name_source']=url
        add('iebc:KE:ward:'+row['ward_code'],'hdx:KE:KE'+row['county_code']+row['constituency_code'],
            'KE',3,row['ward'],'Ward',url,'2022','electoral',metadata=row)
    # Separate national administrative geography, with source-vintage labels.
    url=source('knbs-admin.pdf','https://repository.knbs.or.ke/entities/publication/2695b688-8564-4610-9c0b-c50601411eeb/full')
    cache_path=directory/'knbs-parse-cache.json'
    cache_key=sources['knbs-admin.pdf']['sha256']+hashlib.sha256(inspect.getsource(parse_knbs).encode()).hexdigest()
    cached=json.loads(cache_path.read_text(encoding='utf-8')) if cache_path.exists() else {}
    if cached.get('key')==cache_key:
        codes,rows=cached['codes'],cached['rows']
    else:
        codes,rows=parse_knbs(PdfReader(directory/'knbs-admin.pdf'))
        cache_path.write_text(json.dumps({'key':cache_key,'codes':codes,'rows':rows}),encoding='utf-8')
    county_codes={normalized(name):f'{int(county):03}' for county,name,code,sub in codes}
    sub_codes={(f'{int(county):03}',normalized(sub)):code for county,name,code,sub in codes}
    county=None;chain={};used={};unmatched=[];ambiguous=[]
    for row in rows:
        depth,name=row['depth'],row['name']
        if depth==1:
            county=county_codes.get(normalized(name))
            if not county:raise ValueError('Unknown KNBS county: '+name)
            chain={1:'hdx:KE:KE'+county};continue
        if depth-1 not in chain:raise ValueError('Missing KNBS parent on page '+str(row['page']))
        parent=chain[depth-1]
        division={2:'Subcounty',3:'Division',4:'Location',5:'Sublocation'}[depth]
        code=sub_codes.get((county,normalized(name))) if depth==2 else None
        if depth==2 and not code:
            division='Census area';unmatched.append(row)
        identity=hashlib.sha256((parent+'|'+name).encode()).hexdigest()[:24]
        pk='knbs:KE:subcounty:'+code if code else f'knbs:KE:{division.lower().replace(" ","-")}:'+identity
        chain[depth]=pk
        chain={k:v for k,v in chain.items() if k<=depth}
        if pk in used:
            prior=used[pk]
            prior['selectable']=False
            prior['metadata'].setdefault('ambiguous_source_pages',[prior['metadata']['page']]).append(row['page'])
            ambiguous.append({'id':pk,'name':name,'page':row['page']})
            continue  # Do not manufacture IDs or offer an ambiguous duplicate as a precise unit.
        add(pk,parent,'KE',depth,name,division,url,'2019','administrative_census',
            metadata={**row,'county_code':county,'published_code':code,'identity_method':'published_code' if code else 'source_parent_and_name'})
        used[pk]=records[-1]
    towns,unmatched_towns=parse_towns(PdfReader(directory/'knbs-admin.pdf'),county_codes,max(row['page'] for row in rows))
    for town in towns:
        code=town.get('county_code','/'.join(town.get('county_codes',[])))
        identity=hashlib.sha256((code+'|'+town['name']).encode()).hexdigest()[:24]
        # A cross-county urban centre belongs to the known common ancestor,
        # Kenya. Never assign it arbitrarily to one of its published counties.
        parent='iso3166:KE' if town.get('cross_county') else 'hdx:KE:KE'+code
        add('knbs:KE:town:'+identity,parent,'KE',2,town['name'],'Locality',url,'2019','settlement_census',metadata=town)
    # The gazette is dated evidence, not a claim of a complete 2026 register.
    url=source('addis-gazette.pdf','https://fjli.gov.et/Tedocs/addisfile/a72.pdf')
    tokens={'Arada':'ET140109','Lideta':'ET140105','Kirkos':'ET140106','Addis':'ET140108','Kolife':'ET140103',
        'Kolfe':'ET140103','Bole':'ET140104','Lemi':'ET140111','Yeka':'ET140107','Gullel':'ET140110','Nifas':'ET140102','Akaki':'ET140101'}
    woreda_rows={}
    for row in parse_addis(PdfReader(directory/'addis-gazette.pdf')):
        parent='hdx:ET:'+tokens[row['token']]
        pk='addis:ET:'+tokens[row['token']]+':woreda:'+str(row['number'])
        woreda_rows[pk]=(parent,row)
    for pk,(parent,row) in woreda_rows.items():
        add(pk,parent,'ET',4,'Woreda '+str(row['number']),'Woreda',url,'2021',metadata={**row,'version':'Proclamation 72/2021','coverage_status':'dated_gazette_not_current_completeness'})
    yeka=YekaLinks();url=source('yeka.html','https://www.yekasubcity.gov.et/');yeka.feed((directory/'yeka.html').read_text(encoding='utf-8'))
    for href in sorted(set(yeka.links)):
        number=int(re.search(r'woreda-(\d+)',href)[1]);pk='addis:ET:ET140107:woreda:'+str(number)
        if pk not in woreda_rows:
            add(pk,'hdx:ET:ET140107','ET',4,'Woreda '+str(number),'Woreda',url,'2026',metadata={'listing_url':href})
    # Source-published administrative capitals are named localities, not farm pins.
    url='https://data.humdata.org/dataset/cod-ab-eth';towns=set()
    with zipfile.ZipFile(directory/'ocha-eth-current.zip') as archive:
        member=next(n for n in archive.namelist() if n.endswith('_admincapitals.geojson'))
        for feature in json.loads(archive.read(member))['features']:
            props=feature['properties'];name=props.get('name')
            # Some capital rows retain retired woreda/zone codes (notably Sidama).
            # Use only an existing, source-published ancestor; never invent a
            # replacement woreda or drop a locality with a verified region.
            parent_level=verified_source_parent(props,et_areas)
            if not name or parent_level is None:continue
            parent='hdx:ET:'+props[f'adm{parent_level}_pcode']
            identity=hashlib.sha256((parent+'|'+name).encode()).hexdigest()[:24];pk='hdx:ET:capital:'+identity
            if pk in towns:continue
            towns.add(pk);level=parent_level+1
            add(pk,parent,'ET',level,name,'Locality',url,props.get('valid_on','')[:4],
                metadata={'source_properties':props,'source_geometry':feature.get('geometry'),'precision':'administrative_capital_not_farm',
                    'verified_parent_level':parent_level,'unresolved_deeper_codes':[props.get(f'adm{i}_pcode') for i in (3,2) if i>parent_level and props.get(f'adm{i}_pcode')]})
    # Children of an ambiguous source path cannot become selectable by posting
    # their IDs directly. Addis subcities use their verified selection override.
    blocked={r['id'] for r in records if not r.get('selectable',True)}
    changed=True
    while changed:
        changed=False
        for record in records:
            parent=record.get('selection_parent') or record['parent']
            if parent in blocked and record['id'] not in blocked:
                blocked.add(record['id']);record['selectable']=False
                record['metadata']['quarantined_parent']=parent;changed=True
    counts=Counter((r['country'],r['division']) for r in records)
    return {'nationwide':True,'sources':sources,'records':records,'coverage':{
        'counts':{' '.join(k):v for k,v in sorted(counts.items())},'knbs_unlisted_census_areas':unmatched,
        'knbs_ambiguous_paths':ambiguous,
        'quarantined_manifest_records':len(blocked),
        'knbs_unmatched_town_counties':unmatched_towns,
        'ethiopia_kebele_coverage':'No verified nationwide kebele source in reviewed datasets.',
        'kenya_village_coverage':'No verified nationwide village source in reviewed datasets.',
        'addis_woreda_coverage':f'{len(woreda_rows)} distinct rows in Proclamation 72/2021; later MoH aggregate counts differ. No missing number inferred.'}}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--directory',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();payload=prepare(args.directory)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(payload,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'records':len(payload['records']),'coverage':payload['coverage']},ensure_ascii=True))


if __name__=='__main__':main()
