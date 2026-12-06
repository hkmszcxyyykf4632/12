from football.live_score_feed import gather

if __name__ == '__main__':
    snapshot = gather()
    print(f"Live scores checked: {len(snapshot['rows'])}; unavailable feeds: {snapshot['providersFailed']}")
