"""Собирает только ученические записи маршрута в отдельные файлы вне сайта."""
from pathlib import Path
import re
import sys
import yaml

root = Path(__file__).resolve().parents[1]
chapters = yaml.safe_load((root.parents[1] / 'content/course.yaml').read_text())['chapters']
dest = Path(sys.argv[1])
dest.mkdir(exist_ok=True, parents=True)
for path in ('core', 'full'):
    parts = []
    for ch in chapters:
        number = int(ch['id'][2:])
        if path == 'core' and 8 < number < 15:
            continue
        folder = root / ch['id'] / ('student' if number < 15 else path)
        if number == 4:
            folder /= 'main'
        files = {1:'knowledge', 8:'core-to-15', 14:'full-to-15'}
        card = files.get(number, 'core' if number < 9 else 'skills')
        notes = (folder/(card+'.md')).read_text()
        diary = (folder/'diary.md').read_text()
        if path == 'core' and number < 9:
            notes = re.split(r'^## (?:Дополнительн|Добровольн|Задания со звёздочкой)', notes, flags=re.M)[0]
            lessons = [lesson['id'] for lesson in ch['lessons'] if lesson.get('core')]
            allowed = {key.split('-')[0] for key in lessons} if number == 1 else set(lessons)
            diary = ''.join(section for section in re.split('(?=^## )', diary, flags=re.M)
                            if section.startswith('## ') and section[3:].split()[0].rstrip('.') in allowed)
        parts.append(f'\n# Глава {number}\n'+notes+'\n'+diary)
        if number == 4 and path == 'full':
            parts.append((folder.parent/'deep/diary.md').read_text())
    (dest/(path+'.md')).write_text('\n'.join(parts))
