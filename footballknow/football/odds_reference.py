"""Keep the requested bookmaker separate from secondary-source observations."""
import math
import re

PREFERRED = '澳门彩票有限公司'
BACKUP = '香港赛马会'
HKJC_PAGE = 'https://bet.hkjc.com/ch/football/hdc'
HKJC_VIA = 'HKJC official football'
ALIASES = {'macauslot', 'macaoslot', '澳彩', '澳门', '澳門', '澳门彩票有限公司', '澳門彩票有限公司', '澳门彩票', '澳門彩票'}


def preferred(quote):
    name = re.sub(r'[\s._-]+', '', str(quote.get('provider', '')).casefold())
    return name in ALIASES


def backup_quote(quote):
    return (quote.get('provider') == BACKUP and quote.get('source') == HKJC_PAGE
            and quote.get('via') == HKJC_VIA and quote.get('market') == 'asian-handicap')


def same_reference(quote, before, after):
    same_feed = (quote.get('via') == before.get('via') == after.get('via')
                 and before.get('market') == after.get('market'))
    return same_feed and (all(preferred(q) for q in (quote, before, after))
                          or all(backup_quote(q) for q in (quote, before, after)))


def policy(quotes):
    primary = [q for q in quotes if preferred(q)]
    backup = [q for q in quotes if backup_quote(q)]
    def has_asian(items):
        return any(q.get('market') == 'asian-handicap' and type(q.get('line')) in (int, float)
                   and math.isfinite(q['line']) and abs(q['line']) <= 10 and float(q['line'] * 4).is_integer()
                   for q in items)
    if not has_asian(primary):
        primary = []
    if not has_asian(backup):
        backup = []
    uses_backup = bool(backup and not primary)
    selected = backup if uses_backup else primary
    note = ('澳门当前未取得有效全场让球报价，本次采用香港赛马会，只比较马会自己的变盘。' if uses_backup else
            '本次采用澳门彩票有限公司报价，变盘按同来源、同市场比较。' if primary else
            '澳门及香港赛马会均无可核实的赛前报价，等待更新。')
    return selected, {'preferredProvider': PREFERRED, 'usingPreferred': bool(primary) and not uses_backup,
                      'mode': 'hkjc-fallback' if uses_backup else 'macau' if primary else 'unavailable',
                      'blocked': not bool(selected), 'actualProviders': sorted({q['provider'] for q in selected}),
                      'note': note}
