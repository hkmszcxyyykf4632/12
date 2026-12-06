"""Turn verified observations for one race into individual performance comments."""
import re


def checkpoints(value, finish):
    parts = value if isinstance(value, list) else re.split(r'[\s,，、–-]+', str(value or '').strip())
    if len(parts) < 2 or not all(re.fullmatch(r'[1-9]\d?', str(x)) for x in parts):
        return []
    points = [int(x) for x in parts]
    return points if points[-1] == finish else []


def margin_text(value):
    raw = str(value or '').strip()
    words = {'鼻': '鼻位', '鼻位': '鼻位', '短頭': '短头位', '短頭位': '短头位',
             '頭': '头位', '頭位': '头位', '頸': '颈位', '頸位': '颈位',
             'N': '颈位', 'NK': '颈位', 'HD': '头位', 'SH': '短头位', 'NOSE': '鼻位'}
    if raw in words:
        return words[raw]
    if re.fullmatch(r'(?:[1-9]\d*(?:[- ]\d/\d)?|[1-9]/[1-9])', raw):
        return raw + '个马位'
    return ''


def runner_comment(entry, winner=None):
    place = entry.get('place')
    if entry.get('withdrawn'):
        return '临场退出，不计独赢失败。', False
    if type(place) is not int or place < 1:
        return '没有正式名次，现有记录无法判定失位发生在哪一段。', False
    points = checkpoints(entry.get('running'), place)
    split = entry.get('lastSplit') or {}
    reference = (winner or {}).get('lastSplit') or {}
    margin = margin_text(entry.get('margin')) if place > 1 else ''
    at_finish = f'跑第二，距头马{margin}' if place == 2 and margin else f'跑第{place}'
    if not points:
        comment = (f'以{margin}之差跑第二' if place == 2 and margin else f'正式名次第{place}') + '。'
        if not split:
            return comment + '缺少途中走位，胜负在哪一段分出还看不出来。', False
    else:
        first, before = points[0], points[-2]
        if place == 1:
            if all(p == 1 for p in points):
                comment = '从首个记录点领放到终点，赢在前面取得位置后一路守住。'
            elif before > 1:
                comment = f'到最后一个途中记录点仍在第{before}，末段赶过前马夺冠，胜负是在最后一段分出的。'
            else:
                comment = f'从第{first}推进到领先，进入最后一段后守住头位。' if first > 1 else '途中一度让出领先位置，进入最后一段前已夺回头位并守到终点。'
        elif before > place:
            comment = f'最后一个途中记录点还在第{before}，末段追前{before-place}位，{at_finish}。'
            if place == 2:
                comment += '末段能追，差在收复前段失地后还未越过头马。'
            elif place > 3:
                comment += '后劲有表现，发起追赶时的位置却让它留下太多要追。'
        elif before < place:
            comment = (f'到最后一个途中记录点仍领放，' if before == 1 else f'到最后一个途中记录点仍在第{before}，') + f'末段被{place-before}匹赶过，{at_finish}。'
            if before == 1:
                comment += '这场争胜落空在守不住领先。'
            elif before <= 3 < place:
                comment += '失去前三位置是在最后一段。'
        elif min(points[:-1]) < place:
            comment = f'途中最好曾到第{min(points[:-1])}，到最后一个途中记录点已退至第{before}，其后未能夺回失地，{at_finish}。'
        elif max(points[:-1]) > place:
            comment = f'途中从第{max(points[:-1])}追到第{before}，最后一段再没有提升名次，{at_finish}。'
        elif place == 2:
            comment = '各个记录点均在第二位，能守住前列，全程记录里却没有越过头马。' + (f'终点只差{margin}。' if margin else '')
        else:
            comment = f'各个记录点均在第{place}位，末段没有改变争位形势。'
    if (place != 1 and split and reference and split['metres'] == reference['metres']
            and isinstance(split['seconds'], (int, float)) and isinstance(reference['seconds'], (int, float))):
        diff = round(split['seconds'] - reference['seconds'], 2)
        metres = split['metres']
        comment += (f'同场最后{metres}米比头马快{abs(diff):.2f}秒。' if diff < 0 else
                    f'同场最后{metres}米比头马慢{diff:.2f}秒。' if diff > 0 else
                    f'最后{metres}米与头马用时相同。')
    return comment, bool(points or split)


def race_reading(dossier):
    original = dossier.get('original') or {}
    entries = (dossier.get('raceContext') or {}).get('entries', [])
    by_id = {e['id']: e for e in entries}
    winners = [e for e in entries if e.get('place') == 1]
    pick = original.get('pick')
    selected = list(dict.fromkeys(x for x in [pick, *(original.get('shortlist') or [])] if x))
    sections, process = [], False
    for ident in selected or [w['id'] for w in winners]:
        entry = by_id.get(ident)
        if not entry:
            continue
        text, evidence = runner_comment(entry, winners[0] if len(winners) == 1 else None)
        process |= evidence
        role = '独赢首选' if ident == pick else '关注马' if selected else '头马'
        name = entry.get('name') or ident
        place = entry.get('place')
        verdict = (' · 退出' if entry.get('withdrawn') else ' · 命中' if ident == pick and place == 1
                   else ' · 未中' if ident == pick and type(place) is int and place > 1 else '')
        sections.append({'horseId': ident, 'title': f"{role}　{name}{verdict}", 'text': text,
                         'evidenceIds': list(dict.fromkeys((entry.get('evidenceIds') or []) + ((winners[0].get('splitEvidenceIds') or []) if entry.get('lastSplit') and len(winners) == 1 else [])))})
    if len(winners) == 1 and pick in by_id and not by_id[pick].get('withdrawn'):
        first, head = by_id[pick], winners[0]
        if head['id'] != pick and head['id'] in selected and type(first.get('place')) is int:
            first_positions = checkpoints(first.get('running'), first['place'])
            head_positions = checkpoints(head.get('running'), 1)
            comparison = f"头马{head['name']}也在关注名单里。这次选中了争胜马，独赢错在把{first['name']}排在它前面。"
            if len(first_positions) == len(head_positions) and first_positions and first_positions[-2] > head_positions[-2]:
                comparison += (f"到最后一个途中记录点，{head['name']}已领先首选{first_positions[-2]-head_positions[-2]}个位次。"
                               "下次两匹都靠后追时，选独赢前要比较同程末段和预计起步追赶的位置。")
            sections.insert(0, {'title': '选马得失', 'text': comparison, 'evidenceIds':
                list(dict.fromkeys((first.get('evidenceIds') or []) + (head.get('evidenceIds') or [])))})
    if not selected:
        sections.append({'title': '赛前记录', 'text': '本场没有保存赛前选择，只评价实际表现。'})
    elif not sections:
        sections.append({'title': '赛前记录', 'text': '原选马未能与正式名单配对，暂不能评价这次选马。'})
    return {'version': 'racing-comments-v2', 'processAvailable': process, 'causesVerified': False, 'sections': sections}
