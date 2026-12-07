"""Validate research-to-capture traceability offline; not authentication accuracy."""
import json
import sys
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from legitbot.photo_requirements import AF1_PHOTO_REQUIREMENTS, FULL_MODEL


def main():
    guide = json.loads((ROOT / 'docs/knowledge/af1-inspection.json').read_text(encoding='utf-8'))
    assert guide['schema_version'] == 1
    assert guide['scope'] == FULL_MODEL
    assert guide['status'] == 'desk_research_not_expert_validated'
    assert guide['runtime_authentication_enabled'] is False
    date.fromisoformat(guide['reviewed_on'])
    sources = guide['sources']
    source_ids = {source['id'] for source in sources}
    assert len(source_ids) == len(sources), 'Duplicate source IDs'
    for source in sources:
        assert all(source[field].strip() for field in ('id', 'title', 'kind', 'use', 'limit'))
        url = urlsplit(source['url'])
        assert url.scheme == 'https' and url.netloc, 'Source needs an HTTPS URL'
    assert [zone['zone_id'] for zone in guide['zones']] == [r.id for r in AF1_PHOTO_REQUIREMENTS], 'Zone drift'
    for zone in guide['zones']:
        assert all(zone[field].strip() for field in ('inspect', 'capture', 'limit', 'next_action'))
        assert set(zone['source_ids']) <= source_ids, 'Unknown source reference'
        assert zone['basis'] in {'published_comparison', 'project_capture_protocol'}
        if zone['basis'] == 'published_comparison':
            assert zone['source_ids'], 'Published comparison needs a source'
        else:
            assert not zone['source_ids'], 'Capture-only rationale must not imply external validation'
    print(f"Inspection guide: {len(guide['zones'])} zones, {len(sources)} sources; traceability OK (not expert validation)")


if __name__ == '__main__':
    main()
