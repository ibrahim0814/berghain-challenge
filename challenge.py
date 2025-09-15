import requests

# Berghain Challenge API base URL
BASE_URL = "https://berghain.challenges.listenlabs.ai"
PLAYER_ID = "242dee2b-682e-4d58-954e-75663163e1d5"

# Simple API call function
def call_api(endpoint, method="GET", data=None, headers=None):
    url = f"{BASE_URL}/{endpoint.lstrip('/')}"
    try:
        response = requests.request(method, url, json=data, headers=headers)
        if response.status_code != 200:
            print(f"❌ API Error {response.status_code}: {response.text}")
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        print(f"API call failed: {e}")
        return None

# Berghain Challenge specific functions
def start_game(scenario_id=1):
    """Start a new game for the specified scenario"""
    return call_api(f"/new-game?scenario={scenario_id}&playerId={PLAYER_ID}", method="GET")

def decide_and_next(game_id, person_index, accept=None):
    """Get next person and optionally make decision on previous person"""
    endpoint = f"/decide-and-next?gameId={game_id}&personIndex={person_index}"
    if accept is not None:
        endpoint += f"&accept={str(accept).lower()}"
    
    return call_api(endpoint, method="GET")

def get_first_person(game_id):
    """Get the first person (personIndex=0, no decision needed)"""
    return decide_and_next(game_id, 0)

def parse_game_response(game_data):
    """Parse and display game response in readable format"""
    if not game_data:
        print("No game data received")
        return None
    
    print("=== GAME STARTED ===")
    print(f"Game ID: {game_data.get('gameId', 'Unknown')}")
    
    # Parse constraints
    constraints = game_data.get('constraints', [])
    print(f"\n📋 CONSTRAINTS ({len(constraints)} total):")
    for i, constraint in enumerate(constraints, 1):
        attribute = constraint.get('attribute', 'Unknown')
        min_count = constraint.get('minCount', 0)
        percentage = (min_count / 1000) * 100  # Out of 1000 people
        print(f"  {i}. {attribute}: minimum {min_count} people ({percentage}%)")
    
    # Parse attribute statistics
    stats = game_data.get('attributeStatistics', {})
    frequencies = stats.get('relativeFrequencies', {})
    correlations = stats.get('correlations', {})
    
    print(f"\n📊 ATTRIBUTE FREQUENCIES:")
    for attribute, frequency in frequencies.items():
        percentage = frequency * 100
        print(f"  • {attribute}: {percentage:.1f}% of population")
    
    print(f"\n🔗 ATTRIBUTE CORRELATIONS:")
    printed_pairs = set()
    for attr1, corr_data in correlations.items():
        for attr2, correlation in corr_data.items():
            if attr1 != attr2:  # Skip self-correlation
                # Create a sorted tuple to avoid duplicates
                pair = tuple(sorted([attr1, attr2]))
                if pair not in printed_pairs:
                    print(f"  • {attr1} ↔ {attr2}: {correlation:.3f}")
                    printed_pairs.add(pair)
    
    return {
        'game_id': game_data.get('gameId'),
        'constraints': constraints,
        'frequencies': frequencies,
        'correlations': correlations
    }

def parse_decide_response(response):
    """Parse response from decide-and-next endpoint (minimal output)"""
    if not response:
        return None
    
    status = response.get('status', 'unknown')
    
    if status == "running":
        admitted = response.get('admittedCount', 0)
        rejected = response.get('rejectedCount', 0)
        
        next_person = response.get('nextPerson')
        if next_person:
            person_index = next_person.get('personIndex', 0)
            attributes = next_person.get('attributes', {})
            
            return {
                'status': status,
                'admitted_count': admitted,
                'rejected_count': rejected,
                'person_index': person_index,
                'attributes': attributes
            }
    
    elif status == "completed":
        rejected = response.get('rejectedCount', 0)
        print(f"\n🎉 GAME COMPLETED! Total rejections: {rejected}")
        
    elif status == "failed":
        reason = response.get('reason', 'Unknown error')
        print(f"\n❌ GAME FAILED: {reason}")
    
    return {
        'status': status,
        'response': response
    }

def should_accept_person_original(attributes, constraints, admitted_count, rejected_count, young_count, well_dressed_count):
    """
    ORIGINAL Simple strategy (saved for reference):
    - Accept if young OR well_dressed until BOTH minimums are met
    - Once both minimums are met, accept everyone
    """
    is_young = attributes.get('young', False)
    is_well_dressed = attributes.get('well_dressed', False)

    # Get constraint requirements
    young_required = 0
    well_dressed_required = 0

    for constraint in constraints:
        if constraint['attribute'] == 'young':
            young_required = constraint['minCount']
        elif constraint['attribute'] == 'well_dressed':
            well_dressed_required = constraint['minCount']

    # If we've already met BOTH requirements, accept everyone
    if young_count >= young_required and well_dressed_count >= well_dressed_required:
        return True

    # Otherwise accept if they have either attribute
    return is_young or is_well_dressed

def should_accept_person(attributes, constraints, admitted_count, rejected_count, young_count, well_dressed_count):
    """
    AGGRESSIVE Strategy for high constraints:
    - Always accept if they have BOTH attributes
    - Accept if they have the attribute we need more urgently
    - Only reject if they have neither attribute AND we're not close to capacity
    """
    is_young = attributes.get('young', False)
    is_well_dressed = attributes.get('well_dressed', False)

    # Get constraint requirements
    young_required = 0
    well_dressed_required = 0

    for constraint in constraints:
        if constraint['attribute'] == 'young':
            young_required = constraint['minCount']
        elif constraint['attribute'] == 'well_dressed':
            well_dressed_required = constraint['minCount']

    # If we have both attributes, always accept
    if is_young and is_well_dressed:
        return True
    
    # Calculate remaining capacity and needs
    remaining_capacity = 1000 - admitted_count
    young_needed = max(0, young_required - young_count)
    dressed_needed = max(0, well_dressed_required - well_dressed_count)
    
    # If we're close to capacity (less than 100 spots left), be very selective
    if remaining_capacity < 100:
        # Only accept if they help with a requirement we haven't met
        if is_young and young_needed > 0:
            return True
        if is_well_dressed and dressed_needed > 0:
            return True
        return False
    
    # If both requirements are met, accept everyone
    if young_needed == 0 and dressed_needed == 0:
        return True
    
    # Accept if they have an attribute we still need
    if (is_young and young_needed > 0) or (is_well_dressed and dressed_needed > 0):
        return True
    
    # Reject if they don't have any needed attributes
    return False

# Example usage
if __name__ == "__main__":
    # Start a game with your player ID
    print(f"Using Player ID: {PLAYER_ID}")
    game = start_game(scenario_id=1)
    
    # Parse the game response
    parsed_data = parse_game_response(game)
    
    # Run the game with our strategy
    if parsed_data and parsed_data['game_id']:
        game_id = parsed_data['game_id']
        constraints = parsed_data['constraints']
        
        print(f"\n🎮 Starting game loop with Game ID: {game_id}")
        
        # Get the first person (no decision needed for personIndex=0)
        response = get_first_person(game_id)
        game_state = parse_decide_response(response)
        
        if not game_state:
            print("❌ Failed to get first person. Stopping.")
            exit(1)
        
        person_index = 0
        young_count = 0
        well_dressed_count = 0
        
        # Get requirements
        young_required = 0
        well_dressed_required = 0
        for constraint in constraints:
            if constraint['attribute'] == 'young':
                young_required = constraint['minCount']
            elif constraint['attribute'] == 'well_dressed':
                well_dressed_required = constraint['minCount']
        
        # Open log file for person data
        log_filename = f"person_log_{game_id[:8]}.txt"
        with open(log_filename, 'w') as f:
            f.write("person_index,is_young,is_well_dressed,decision\n")  # CSV header
        
        # Main game loop
        while game_state and game_state['status'] == 'running':
            attributes = game_state['attributes']
            admitted_count = game_state['admitted_count']
            rejected_count = game_state['rejected_count']
            
            is_young = attributes.get('young', False)
            is_well_dressed = attributes.get('well_dressed', False)
            
            # Use our improved strategy to decide
            should_accept = should_accept_person(attributes, constraints, admitted_count, rejected_count, young_count, well_dressed_count)
            
            # Update our counts if we're accepting
            if should_accept:
                if is_young:
                    young_count += 1
                if is_well_dressed:
                    well_dressed_count += 1
            
            # Improved output format - one line with person# and attributes
            young_icon = "Y" if is_young else "-"
            dressed_icon = "D" if is_well_dressed else "-"
            decision = "ACCEPT" if should_accept else "REJECT"
            
            # Progress toward requirements
            young_progress = f"{young_count}/{young_required}"
            dressed_progress = f"{well_dressed_count}/{well_dressed_required}"
            
            print(f"Person #{person_index:4d}: [{young_icon}{dressed_icon}] {decision:6s} | Y:{young_progress:8s} D:{dressed_progress:8s} | Admitted:{admitted_count:3d} Rejected:{rejected_count:4d}")
            
            # Log person data to file
            with open(log_filename, 'a') as f:
                f.write(f"{person_index},{is_young},{is_well_dressed},{should_accept}\n")
            
            # Make decision and get next person
            response = decide_and_next(game_id, person_index, accept=should_accept)
            game_state = parse_decide_response(response)
            
            # Update person_index based on response if available
            if game_state and 'person_index' in game_state:
                person_index = game_state['person_index']
            
            # Optional: Add a small delay to avoid overwhelming the API
            # import time; time.sleep(0.1)
        
        # Game finished
        if game_state:
            if game_state['status'] == 'completed':
                print(f"\n🎉 SUCCESS! Game completed with {game_state['response'].get('rejectedCount', 0)} rejections")
            elif game_state['status'] == 'failed':
                print(f"\n❌ FAILED: {game_state['response'].get('reason', 'Unknown error')}")
 
        
