"""Checks the wiki against the code: python wiki/check.py, from anywhere.

Exits with 1 on an error. Lists the pages whose sources changed since the
commit they were checked against, without failing."""
import functools
import os
import re
import subprocess
import sys
from urllib.parse import unquote

# A code span names a path when it has a slash or ends in one of these.
EXTENSIONS = ('.py', '.js', '.jsx', '.mjs', '.css', '.json', '.md', '.yml',
              '.mk', '.txt', '.csv', '.geojson', '.html', '.svg', '.png',
              '.jpg', '.sh')
NOT_IN_PATH = set(' <>*{}$?@')
# A top folder with one of these is code, so some page has to cover it.
PROJECT_FILES = ('makefile', 'package.json')

LINK = re.compile(r'!?\[[^\]]*\]\(([^)\s]+)[^)]*\)')
CODE = re.compile(r'`([^`]+)`')
HEADING = re.compile(r'^#{1,6}\s+(.*?)(?:\s+#+)?\s*$')
FENCE = re.compile(r'^\s*(```|~~~)')

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.normpath(subprocess.run(
    ['git', 'rev-parse', '--show-toplevel'], cwd=HERE,
    capture_output=True, encoding='utf-8').stdout.strip())
INDEX = os.path.join(HERE, 'README.md')


def git(*args):
    """Runs git in the top folder. Returns its output, or None if it fails."""
    done = subprocess.run(['git', *args], cwd=TOP,
                          capture_output=True, encoding='utf-8')
    return done.stdout if done.returncode == 0 else None


def rel(path):
    """The path from the top folder, with forward slashes."""
    return os.path.relpath(path, TOP).replace(os.sep, '/')


def read_page(path):
    """A page's frontmatter as a dict, and its lines outside code blocks."""
    with open(path, encoding='utf-8') as file:
        lines = file.read().splitlines()
    meta = {}
    if lines[:1] == ['---'] and '---' in lines[1:]:
        end = lines.index('---', 1)
        for line in lines[1:end]:
            key, _, value = line.partition(':')
            meta[key.strip()] = value.strip()
        lines = lines[end + 1:]
    kept, fenced = [], False
    for line in lines:
        if FENCE.match(line):
            fenced = not fenced
        elif not fenced:
            kept.append(line)
    return meta, kept


@functools.cache
def anchors(path):
    """The ids GitHub gives the headings of a Markdown file."""
    ids, seen = set(), {}
    for line in read_page(path)[1]:
        match = HEADING.match(line)
        if match:
            text = re.sub(r'\[([^\]]*)\]\([^)]*\)', r'\1', match.group(1))
            slug = re.sub(r'[^\w\- ]', '', text.lower()).replace(' ', '-')
            ids.add(f'{slug}-{seen[slug]}' if slug in seen else slug)
            seen[slug] = seen.get(slug, 0) + 1
    return ids


def links(lines):
    """The targets of the relative links and images, outside code spans."""
    targets = [target for line in lines
               for target in LINK.findall(CODE.sub('', line))]
    return [target for target in targets
            if not target.startswith('/') and not re.match(r'\w+:', target)]


def names_path(span):
    """Whether a code span names a path from the top folder."""
    return (not NOT_IN_PATH & set(span)
            and not span.startswith(('/', 'http'))
            and ('/' in span or span.endswith(EXTENSIONS)))


def check_text(page, lines, errors):
    """Checks a page's links, and the paths in its code spans."""
    for target in links(lines):
        name, _, heading = unquote(target).partition('#')
        path = os.path.normpath(os.path.join(os.path.dirname(page), name))
        path = path if name else page
        if not os.path.exists(path):
            errors.append(f'{rel(page)}: link to a missing file: {target}')
        elif heading and path.endswith('.md') and heading not in anchors(path):
            errors.append(f'{rel(page)}: link to a missing heading: {target}')
    for span in (span for line in lines for span in CODE.findall(line)):
        if names_path(span) and not os.path.exists(os.path.join(TOP, span)):
            errors.append(f'{rel(page)}: no such path: {span}')


def check_meta(page, meta, files, errors, behind):
    """Checks a page's sources and commit. Returns its sources."""
    sources = [s.strip() for s in meta.get('sources', '').split(',')]
    sources = [source for source in sources if source]
    checked = meta.get('checked', '')
    if not sources or not checked:
        errors.append(f'{rel(page)}: needs sources and checked at the top')
        return sources
    for source in sources:
        folder = source.rstrip('/') + '/'
        if not any(f == source or f.startswith(folder) for f in files):
            errors.append(f'{rel(page)}: git does not track {source}')
    if git('rev-parse', '--verify', '--quiet', checked + '^{commit}') is None:
        errors.append(f'{rel(page)}: checked {checked} is not a commit here.'
                      ' It may come from a pull request that was squashed.')
        return sources
    changed = git('diff', '--name-only', checked, '--', *sources) or ''
    if changed:
        behind.append(f'{rel(page)} is behind {checked}: '
                      + ', '.join(changed.splitlines()))
    return sources


def main():
    files = git('ls-files').splitlines()
    pages = sorted(os.path.join(root, name)
                   for root, _, names in os.walk(HERE)
                   for name in names if name.endswith('.md'))
    errors, behind, covered = [], [], set()
    for page in pages:
        meta, lines = read_page(page)
        check_text(page, lines, errors)
        if page != INDEX:
            sources = check_meta(page, meta, files, errors, behind)
            covered.update(source.rstrip('/') for source in sources)

    linked = {os.path.normpath(os.path.join(HERE, name.partition('#')[0]))
              for name in map(unquote, links(read_page(INDEX)[1]))}
    for page in pages:
        if page != INDEX and page not in linked:
            errors.append(f'{rel(page)}: wiki/README.md does not link to it')

    folders = {f.split('/')[0] for f in files
               if f.count('/') == 1 and f.split('/')[1] in PROJECT_FILES}
    for folder in sorted(folders):
        if not any(c == folder or c.startswith(folder + '/') for c in covered):
            errors.append(f'{folder}/: no page has it in its sources')

    for line in errors + behind:
        print(line)
    print(f'{len(errors)} error{"" if len(errors) == 1 else "s"}, '
          f'{len(behind)} page{"" if len(behind) == 1 else "s"} behind.')
    return 1 if errors else 0


if __name__ == '__main__':
    sys.exit(main())
