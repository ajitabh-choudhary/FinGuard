import pandas as pd
import networkx as nx

def parse_transaction_text(filepath):
    records = []
    with open(filepath, 'r', encoding='utf-8') as f:
        lines = f.readlines()
        
    for line in lines:
        line = line.strip()
        if not line or line.startswith('#'):
            continue
            
        parts = line.split('|')
        if len(parts) >= 6:
            tx_id = parts[0].strip()
            sender = parts[1].strip()
            receiver = parts[2].strip()
            try:
                amount = float(parts[3].strip())
            except ValueError:
                amount = 0.0
            timestamp = parts[4].strip()
            tx_type = parts[5].strip()
            
            if tx_id and sender and receiver:
                records.append({
                    'TxID': tx_id,
                    'Sender': sender,
                    'Receiver': receiver,
                    'Amount': amount,
                    'Timestamp': timestamp,
                    'Type': tx_type,
                    'suspicious': False,
                    'flags': []
                })
                
    df = pd.DataFrame(records)
    if not df.empty:
        df['Timestamp'] = pd.to_datetime(df['Timestamp'])
    return df

def run_anomaly_rules(df, val_threshold, vel_count, vel_mins, loop_mins):
    if df.empty:
        return df, []
        
    df['suspicious'] = False
    df['flags'] = [list() for _ in range(len(df))]
    
    # Rule 1: High Value Threshold
    high_val_mask = df['Amount'] > val_threshold
    df.loc[high_val_mask, 'suspicious'] = True
    for idx in df[high_val_mask].index:
        df.at[idx, 'flags'].append(f"High Value: ${df.at[idx, 'Amount']:.2f}")
        
    # Rule 2: Velocity Check
    for sender, group in df.groupby('Sender'):
        if len(group) < vel_count:
            continue
        group = group.sort_values('Timestamp')
        times = group['Timestamp'].tolist()
        indices = group.index.tolist()
        
        for i in range(len(times)):
            window_end = times[i] + pd.Timedelta(minutes=vel_mins)
            count = 1
            j = i + 1
            while j < len(times) and times[j] <= window_end:
                count += 1
                j += 1
            if count >= vel_count:
                for k in range(i, j):
                    idx = indices[k]
                    df.at[idx, 'suspicious'] = True
                    v_flag = f"Velocity Alert: {count} tx in {vel_mins}m"
                    if v_flag not in df.at[idx, 'flags']:
                        df.at[idx, 'flags'].append(v_flag)
                        
    # Rule 3: Circular money laundering loops
    G = nx.DiGraph()
    for _, row in df.iterrows():
        G.add_edge(row['Sender'], row['Receiver'])
        
    cycles = list(nx.simple_cycles(G))
    print(f"DEBUG: All simple cycles found: {cycles}")
    flagged_loops = []
    
    for cycle in cycles:
        if len(cycle) < 2 or len(cycle) > 4:
            continue
            
        # Try all rotational shifts of the cycle to trace chronological flow
        cycle_flagged = False
        for shift in range(len(cycle)):
            rotated_cycle = cycle[shift:] + cycle[:shift]
            
            cycle_edges = []
            for i in range(len(rotated_cycle)):
                u = rotated_cycle[i]
                v = rotated_cycle[(i + 1) % len(rotated_cycle)]
                cycle_edges.append((u, v))
                
            edge_txs = []
            valid_cycle = True
            for u, v in cycle_edges:
                txs = df[(df['Sender'] == u) & (df['Receiver'] == v)].sort_values('Timestamp')
                if txs.empty:
                    valid_cycle = False
                    break
                edge_txs.append(txs.to_dict('records'))
                
            if not valid_cycle:
                continue
                
            def find_ordered_chain(edge_idx, last_time, path_tx_ids, start_time):
                if edge_idx == len(edge_txs):
                    if last_time - start_time <= pd.Timedelta(minutes=loop_mins):
                        return path_tx_ids
                    return None
                    
                for tx in edge_txs[edge_idx]:
                    tx_time = tx['Timestamp']
                    if last_time is None:
                        result = find_ordered_chain(edge_idx + 1, tx_time, [tx['TxID']], tx_time)
                        if result: return result
                    elif tx_time > last_time:
                        result = find_ordered_chain(edge_idx + 1, tx_time, path_tx_ids + [tx['TxID']], start_time)
                        if result: return result
                return None
                
            chain = find_ordered_chain(0, None, [], None)
            if chain:
                flagged_loops.append(rotated_cycle)
                for tx_id in chain:
                    idx = df[df['TxID'] == tx_id].index[0]
                    df.at[idx, 'suspicious'] = True
                    loop_desc = " -> ".join(rotated_cycle) + " -> " + rotated_cycle[0]
                    if f"Circular Loop: {loop_desc}" not in df.at[idx, 'flags']:
                        df.at[idx, 'flags'].append(f"Circular Loop: {loop_desc}")
                cycle_flagged = True
                break # Stop checking other rotations if this one was flagged
                
    return df, flagged_loops

def main():
    dataset_path = r'c:\Users\Ajitabh Choudhary\OneDrive\Desktop\project\financial_sample_dataset.txt'
    print("--- PARSING TRANSACTION DATASET ---")
    df = parse_transaction_text(dataset_path)
    print(f"Successfully loaded {len(df)} transactions.")
    
    print("\n--- RUNNING FRAUD ENGINE SCAN ---")
    df, loops = run_anomaly_rules(df, val_threshold=10000.0, vel_count=3, vel_mins=5, loop_mins=60)
    
    print(f"Total Suspicious Transactions Flagged: {len(df[df['suspicious']])}")
    print(f"Detected Chronological Loops: {loops}")
    
    print("\nDetailed Suspicious Logs:")
    suspicious_logs = df[df['suspicious']]
    for _, row in suspicious_logs.iterrows():
        print(f"TxID: {row['TxID']} | {row['Sender']} -> {row['Receiver']} | Amount: ${row['Amount']:.2f} | Flags: {row['flags']}")

if __name__ == '__main__':
    main()
