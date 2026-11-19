"""Read cell values and formulas from .xlsx workbooks with the standard library.

Values are the results the spreadsheet application saved with the file. Nothing
is recalculated here, so a workbook must have been saved by Excel or LibreOffice
for its formula results to be present.
"""
import datetime
import re
import zipfile
import xml.etree.ElementTree as ET

NS = {'m': 'http://schemas.openxmlformats.org/spreadsheetml/2006/main',
      'r': 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'}
REL = '{http://schemas.openxmlformats.org/package/2006/relationships}Relationship'
EXCEL_EPOCH = datetime.date(1899, 12, 30)


def column_number(letters):
    number = 0
    for ch in letters:
        number = number * 26 + ord(ch) - 64
    return number


def column_letters(number):
    letters = ''
    while number:
        number, rest = divmod(number - 1, 26)
        letters = chr(65 + rest) + letters
    return letters


def split_ref(ref):
    letters, digits = re.fullmatch(r'([A-Z]+)(\d+)', ref).groups()
    return letters, int(digits)


def excel_date(serial):
    return EXCEL_EPOCH + datetime.timedelta(days=int(serial))


def _shared_strings(z):
    if 'xl/sharedStrings.xml' not in z.namelist():
        return []
    root = ET.fromstring(z.read('xl/sharedStrings.xml'))
    return [''.join(t.text or '' for t in si.iter('{%s}t' % NS['m'])) for si in root.findall('m:si', NS)]


def _sheet_paths(z):
    book = ET.fromstring(z.read('xl/workbook.xml'))
    rels = {r.get('Id'): r.get('Target') for r in ET.fromstring(z.read('xl/_rels/workbook.xml.rels')).iter(REL)}
    paths = {}
    for sheet in book.find('m:sheets', NS):
        target = rels[sheet.get('{%s}id' % NS['r'])]
        paths[sheet.get('name')] = target.lstrip('/') if target.startswith('/') else 'xl/' + target
    return paths


def _value(cell, strings):
    kind = cell.get('t')
    v = cell.find('m:v', NS)
    if kind == 'inlineStr':
        return ''.join(t.text or '' for t in cell.iter('{%s}t' % NS['m']))
    if v is None:
        return None
    text = v.text or ''
    if kind == 's':
        return strings[int(text)]
    if kind in ('str', 'e'):
        return text
    if kind == 'b':
        return text == '1'
    number = float(text)
    return int(number) if number.is_integer() and 'E' not in text.upper() and '.' not in text else number


def read_workbook(path):
    """Return {sheet name: {cell ref: {'value', 'formula', 'formula_attributes'}}} for every sheet.

    A cell that repeats a shared formula has no formula text of its own; it is
    marked by ``formula_attributes`` (``t='shared'`` and its group ``si``).
    Typed-in values have ``formula`` None and empty ``formula_attributes``.
    """
    with zipfile.ZipFile(path) as z:
        strings = _shared_strings(z)
        sheets = {}
        for name, sheet_path in _sheet_paths(z).items():
            cells = {}
            for cell in ET.fromstring(z.read(sheet_path)).iter('{%s}c' % NS['m']):
                f = cell.find('m:f', NS)
                value = _value(cell, strings)
                if value is None and f is None:
                    continue
                cells[cell.get('r')] = {'value': value,
                                        'formula': f.text if f is not None and f.text else None,
                                        'formula_attributes': dict(f.attrib) if f is not None else {}}
            sheets[name] = cells
        return sheets


def is_typed(cell):
    """True when a cell holds a typed-in value rather than any formula."""
    return cell['formula'] is None and not cell['formula_attributes']


def row_values(cells, row, first_column, last_column):
    """Values across one row, keyed by column letters; missing cells are None."""
    return {column_letters(c): cells.get(f'{column_letters(c)}{row}', {}).get('value')
            for c in range(column_number(first_column), column_number(last_column) + 1)}
