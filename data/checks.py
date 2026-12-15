"""
Checks on a document's fields that the collections' writes share.
"""
# Why a document is rejected
MISSING = 'Missing fields'
UNKNOWN = 'Unknown fields'
NOT_TEXT = 'must be text'


def check_fields(doc, fields, text_fields, optional=()):
    """
    Raise ValueError, with the reason, unless doc has every one of fields
    and no others but optional ones, with text in each of text_fields,
    which are some of fields. Call this before using a field in a query:
    one that holds a dict would run as part of it.
    """
    missing = set(fields) - set(doc)
    if missing:
        raise ValueError(f'{MISSING}: {sorted(missing)}')
    unknown = set(doc) - set(fields) - set(optional)
    if unknown:
        raise ValueError(f'{UNKNOWN}: {sorted(unknown)}')
    for field in text_fields:
        if not isinstance(doc[field], str):
            raise ValueError(f'{field} {NOT_TEXT}: {doc[field]!r}')
