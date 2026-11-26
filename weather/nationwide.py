"""Additive, source-code-based integration; never infer electoral parents from geometry."""
import re
from collections import Counter
from django.core.exceptions import ValidationError
from django.db import transaction
from .models import AdministrativeArea


def normalized(value):
    return re.sub(r'[^\w]+', '', value.casefold(), flags=re.UNICODE)


@transaction.atomic
def integrate(records):
    """Records are explicit reviewed source rows, ordered parent before child.

    Preserve existing PKs, published parent IDs, names and geometry. A separately
    verified selection parent corrects cross-source relationships without erasing
    their original provenance. Repeated imports reuse official code mappings.
    """
    areas = list(AdministrativeArea.objects.defer('geometry').all())
    by_id = {area.pk:area for area in areas}
    official = {area.source_metadata.get('official_id'):area for area in areas if area.source_metadata.get('official_id')}
    ward_candidates = {}
    for area in areas:
        if area.country_code == 'KE' and area.level == 3 and area.active and area.division_name == 'Ward':
            parent = by_id.get(area.parent_id)
            county = by_id.get(parent.parent_id) if parent else None
            if county:
                ward_candidates.setdefault((county.pk,normalized(area.name)),[]).append(area)
    counts = Counter()
    mapped = {}
    for record in records:
        pk = record['id']
        country = record['country']
        parent_id = mapped.get(record.get('parent'),record.get('parent'))
        parent = by_id.get(parent_id)
        if country not in ('ET','KE') or not parent or parent.country_code != country:
            raise ValidationError('Missing or foreign source parent: '+pk)
        source = record['source']
        if not source.startswith(('https://data.humdata.org/','https://www.iebc.or.ke/','https://repository.knbs.or.ke/',
                                  'https://fjli.gov.et/','https://www.yekasubcity.gov.et/','https://addiscadaster.gov.et/')):
            raise ValidationError('Unreviewed geographic source: '+source)
        area = by_id.get(pk) or official.get(pk)
        if area is None and record['division'] == 'Ward' and country == 'KE':
            county_id = parent.parent_id
            candidates = ward_candidates.get((county_id,normalized(record['name'])),[])
            candidates = [a for a in candidates if not a.source_metadata.get('official_id')]
            if len(candidates) > 1:
                # Repeated ward names in one county are legitimate. Prefer an
                # exact published constituency ID; never choose the first row.
                candidates = [a for a in candidates if (a.selection_parent_id or a.parent_id)==parent.pk]
                if len(candidates) != 1:
                    raise ValidationError('Ambiguous existing ward; explicit review required: '+pk)
            if candidates:
                area = candidates[0]
        created = area is None
        if created:
            area = AdministrativeArea(id=pk,parent=parent,country_code=country,iso3={'ET':'ETH','KE':'KEN'}[country],
                level=record['level'],name=record['name'],source=source,
                source_year=record.get('year',''),source_version=record.get('version',''),license=record.get('license',''))
        elif area.country_code != country or area.level != record['level']:
            raise ValidationError('Conflicting existing source identifier: '+pk)
        before = None if created else {field:getattr(area,field) for field in
            ('division_name','hierarchy_kind','aliases','source_metadata','selection_parent_id','selectable')}
        area.division_name = record['division']
        area.hierarchy_kind = record.get('kind','administrative')
        area.selectable = record.get('selectable',True)
        aliases = [*area.aliases,*record.get('aliases',[])]
        if record['name'] != area.name:
            aliases.append(record['name'])
        area.aliases = list(dict.fromkeys(value.strip() for value in aliases if value and value.strip() and value.strip()!=area.name))
        metadata = {**area.source_metadata,**record.get('metadata',{})}
        metadata.update(official_id=pk,verified_parent=record['parent'],verified_source=source,verified_year=record.get('year',''))
        area.source_metadata = metadata
        if area.parent_id != parent.pk:
            area.selection_parent = parent
        elif record.get('selection_parent'):
            target = mapped.get(record['selection_parent'],record['selection_parent'])
            if target not in by_id or by_id[target].country_code != country:
                raise ValidationError('Invalid selection parent: '+pk)
            area.selection_parent = by_id[target]
        if created:
            area.save(force_insert=True)
        else:
            after = {field:getattr(area,field) for field in before}
            if before != after:
                area.save(update_fields=['division_name','hierarchy_kind','aliases','source_metadata','selection_parent','selectable'])
        by_id[area.pk] = area
        official[pk] = area
        mapped[pk] = area.pk
        counts['created' if created else 'reused'] += 1
    return dict(counts)
