import os

def parse_dataset(filepath):
    users = {}
    friendships = []
    
    with open(filepath, 'r', encoding='utf-8') as f:
        lines = f.readlines()
        
    for line in lines:
        line = line.strip()
        if not line or line.startswith('#'):
            continue
            
        if '--' in line:
            parts = line.split('--')
            if len(parts) == 2:
                id1 = parts[0].strip()
                id2 = parts[1].strip()
                if id1 and id2:
                    friendships.append((id1, id2))
        elif '|' in line:
            parts = line.split('|')
            if len(parts) >= 2:
                id_val = parts[0].strip()
                name = parts[1].strip()
                age = int(parts[2].strip()) if len(parts) > 2 and parts[2].strip().isdigit() else 30
                occupation = parts[3].strip() if len(parts) > 3 else 'Unknown'
                location = parts[4].strip() if len(parts) > 4 else 'Unknown'
                
                interests = []
                if len(parts) > 5 and parts[5].strip():
                    interests = [i.strip().lower() for i in parts[5].split(',') if i.strip()]
                    
                if id_val and name:
                    users[id_val] = {
                        'id': id_val,
                        'name': name,
                        'age': age,
                        'occupation': occupation,
                        'location': location,
                        'interests': interests,
                        'friends': set()
                    }
                    
    for id1, id2 in friendships:
        if id1 in users and id2 in users:
            users[id1]['friends'].add(id2)
            users[id2]['friends'].add(id1)
            
    return users, len(friendships)

def find_shortest_path(users, start_id, end_id):
    if start_id not in users or end_id not in users:
        return None
    if start_id == end_id:
        return [start_id]
        
    queue = [[start_id, [start_id]]]
    visited = {start_id}
    
    while queue:
        curr, path = queue.pop(0)
        
        for neighbor in users[curr]['friends']:
            if neighbor == end_id:
                return path + [end_id]
            if neighbor not in visited:
                visited.add(neighbor)
                queue.append([neighbor, path + [neighbor]])
                
    return None

def get_recommendations(users, target_id):
    target = users[target_id]
    recs = []
    
    for u_id, user in users.items():
        if u_id == target_id or u_id in target['friends']:
            continue
            
        # Mutual friends
        mutuals = target['friends'].intersection(user['friends'])
        mutual_count = len(mutuals)
        
        # Jaccard Interest Similarity
        interest_score = 0.0
        shared_interests = []
        if target['interests'] and user['interests']:
            t_set = set(target['interests'])
            u_set = set(user['interests'])
            intersection = t_set.intersection(u_set)
            union = t_set.union(u_set)
            interest_score = len(intersection) / len(union)
            shared_interests = list(intersection)
            
        # Demographics
        same_loc = target['location'].lower() == user['location'].lower()
        same_occ = target['occupation'].lower() == user['occupation'].lower()
        
        # Scoring weighting
        mutual_weight = min(60, mutual_count * 25)
        interest_weight = interest_score * 30
        loc_weight = 10 if same_loc else 0
        occ_weight = 10 if same_occ else 0
        
        total_score = round(mutual_weight + interest_weight + loc_weight + occ_weight)
        
        if total_score > 0:
            recs.append({
                'name': user['name'],
                'score': total_score,
                'mutual_count': mutual_count,
                'shared_interests': shared_interests,
                'location': user['location']
            })
            
    recs.sort(key=lambda x: x['score'], reverse=True)
    return recs[:4]

def main():
    dataset_path = r'c:\Users\Ajitabh Choudhary\OneDrive\Desktop\project\social_network_sample.txt'
    print(f"--- VERIFYING DATASET PARSING ---")
    print(f"Loading dataset from: {dataset_path}")
    
    users, total_edges = parse_dataset(dataset_path)
    print(f"Successfully loaded {len(users)} profiles and {total_edges} friendships.")
    
    print("\n--- VERIFYING SHORTEST PATH (BFS) ---")
    start, end = "3", "5" # Charlie Brown to Ethan Wright
    print(f"Tracing path from '{users[start]['name']}' (ID {start}) to '{users[end]['name']}' (ID {end})...")
    path = find_shortest_path(users, start, end)
    if path:
        path_names = [users[uid]['name'] for uid in path]
        print(f"Path Found ({len(path)-1} degrees of separation):")
        print(" -> ".join(path_names))
    else:
        print("No path found.")
        
    print("\n--- VERIFYING RECOMMENDATION SYSTEM ---")
    target = "1" # Alice Smith
    print(f"Calculating recommendations for '{users[target]['name']}' (ID {target})...")
    print(f"Current friends: {', '.join([users[fid]['name'] for fid in users[target]['friends']])}")
    recs = get_recommendations(users, target)
    for idx, r in enumerate(recs, 1):
        print(f"{idx}. {r['name']}: Match Score = {r['score']}%")
        print(f"   Details: {r['mutual_count']} mutual friends, Shared interests: {r['shared_interests']}, Location: {r['location']}")

if __name__ == '__main__':
    main()
