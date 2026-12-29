"""Join one Server inventory with one client declaration, without loading upstream code."""

import re
import tomllib

INVENTORY = 'docs/api/operations.toml'
# Reviewed public snapshots only. Never fetch private client code in Pages.
CLIENTS = {'phone': ('Phone', '2026-12-29', 'https://github.com/eupho-project/eupho-server/issues/173')}
STATUSES = {'implemented', 'partial', 'missing', 'not_applicable'}
PATH = re.compile(r'(?:/(?:[a-z0-9_-]+|\{[A-Za-z_][A-Za-z_0-9]*\}))+')


def key(row):
    method, path = row['method'], row['path']
    if method not in ('GET', 'POST', 'PUT', 'PATCH', 'DELETE', 'HEAD', 'OPTIONS', 'TRACE'):
        raise ValueError(f'Invalid HTTP method: {method}')
    if not isinstance(path, str) or not PATH.fullmatch(path) or path.startswith('/api/'):
        raise ValueError(f'Expected a path without the version prefix: {path}')
    return method, re.sub(r'\{[^}]+\}', '{}', path)


def text(value):
    if not isinstance(value, str) or not value.strip() or len(value) > 1024:
        raise ValueError('Expected nonempty text of at most 1024 characters')
    return value.strip()


def parse(source, *, client):
    doc = tomllib.loads(source)
    allowed = {'schema_version', 'api_version', 'operations'}
    if client:
        allowed.add('client_version')
    if (doc.keys() - allowed or type(doc.get('schema_version')) is not int
            or doc['schema_version'] != 1 or not isinstance(doc.get('operations'), list)):
        raise ValueError('Expected schema_version = 1 and an array of operations')
    text(doc.get('api_version'))
    if 'client_version' in doc:
        text(doc['client_version'])
    entries = {}
    for row in doc['operations']:
        if not isinstance(row, dict) or not {'method', 'path'} <= row.keys():
            raise ValueError('Missing operation method or path')
        op = key(row)
        if op in entries:
            raise ValueError(f'Duplicate operation: {op}')
        if client:
            if row.keys() - {'method', 'path', 'status', 'since', 'description', 'entrances', 'limitations', 'references'}:
                raise ValueError(f'Unexpected mapping field for {op}')
            if not isinstance(row.get('status'), str) or row['status'] not in STATUSES:
                raise ValueError(f'Invalid status for {op}')
            for field in ('since', 'description'):
                if field in row:
                    text(row[field])
            for field in ('entrances', 'limitations', 'references'):
                values = row.get(field, [])
                if not isinstance(values, list):
                    raise ValueError(f'Expected list for {field} of {op}')
                for value in values:
                    text(value)
            if row['status'] in ('implemented', 'partial') and not row.get('entrances'):
                raise ValueError(f'Missing entrances for {op}')
            if row['status'] == 'partial' and not row.get('limitations'):
                raise ValueError(f'Missing limitations for {op}')
            for url in row.get('references', []):
                if not re.fullmatch(r'https://github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+/[^\s\\<>]+', url):
                    raise ValueError(f'Expected a GitHub HTTPS reference for {op}')
        else:
            if row.keys() != {'method', 'path', 'summary', 'group', 'deprecated', 'doc'} or type(row['deprecated']) is not bool:
                raise ValueError(f'Invalid inventory entry for {op}')
            for field in ('summary', 'group', 'doc'):
                text(row[field])
        entries[op] = row
    return doc, entries


def join(server, client, pages):
    inventory, operations = parse(server, client=False)
    if not operations:
        raise ValueError('Empty Server index')
    api = inventory['api_version']
    mapping, rows = parse(client, client=True) if client is not None else ({}, {})
    if mapping and mapping['api_version'] != api:
        raise ValueError('Client mapping and Server index refer to different API versions')
    guides = {page['file']: name for name, page in pages.items()}
    result = []
    for op, row in operations.items():
        if row['doc'] not in guides or not row['doc'].startswith('docs/api/'):
            raise ValueError(f'Missing published HTTP guide for {op}')
        result.append({**row, 'doc': f"./{guides[row['doc']]}.html",
                       'support': rows.pop(op, {'status': 'unknown'})})
    return {'api_version': api, 'client_version': mapping.get('client_version'),
            'available': client is not None, 'operations': result, 'unmatched': list(rows.values())}
