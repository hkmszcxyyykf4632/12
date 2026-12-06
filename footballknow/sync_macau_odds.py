from football.macau_odds import refresh

if __name__ == '__main__':
    result = refresh()
    print(f"Macau official odds: {result['quotedEvents']}/{result['events']} events; {result['mappedDailyEvents']} daily identities matched")
