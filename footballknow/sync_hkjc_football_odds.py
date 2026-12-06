from football.hkjc_football_odds import refresh

if __name__ == '__main__':
    result = refresh()
    print(f"HKJC full-time handicaps: {result['quotedEvents']} quoted, {result['mappedDailyEvents']} matched")
