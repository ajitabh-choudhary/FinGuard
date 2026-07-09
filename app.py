import streamlit as st
import pandas as pd
import numpy as np
import networkx as nx
from pyvis.network import Network
import tempfile
import os
import plotly.express as px

# Set page configuration
st.set_page_config(
    page_title="FinGuard | Financial Anomaly Analyzer",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom dark-theme CSS injection
st.markdown("""
<style>
    .stApp {
        background-color: #0b0f19;
        background-image: 
            radial-gradient(at 0% 0%, rgba(244, 63, 94, 0.08) 0px, transparent 50%),
            radial-gradient(at 100% 0%, rgba(99, 102, 241, 0.08) 0px, transparent 50%),
            radial-gradient(at 50% 100%, rgba(6, 182, 212, 0.04) 0px, transparent 50%);
        color: #f8fafc;
        font-family: 'Outfit', sans-serif;
    }
    
    h1, h2, h3, h4, h5, h6 {
        color: #f8fafc !important;
        font-weight: 700 !important;
    }
    .stText, p, span, label {
        color: #cbd5e1 !important;
    }
    
    .glass-card {
        background: rgba(16, 22, 38, 0.55);
        border: 1px solid rgba(255, 255, 255, 0.06);
        border-radius: 16px;
        padding: 20px;
        margin-bottom: 20px;
        box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.4);
    }
    
    .status-badge {
        display: inline-flex;
        align-items: center;
        gap: 8px;
        padding: 6px 14px;
        background: rgba(255, 255, 255, 0.03);
        border: 1px solid rgba(255, 255, 255, 0.07);
        border-radius: 9999px;
        font-size: 0.75rem;
        font-weight: 600;
        margin-bottom: 10px;
    }
    
    .status-dot {
        width: 8px;
        height: 8px;
        border-radius: 50%;
        display: inline-block;
    }
    .status-dot.live {
        background-color: #f43f5e;
        box-shadow: 0 0 8px #f43f5e;
        animation: pulseRadar 1.8s infinite alternate;
    }
    .status-dot.empty {
        background-color: #64748b;
        box-shadow: 0 0 8px #64748b;
    }
    
    .metric-box {
        background: rgba(255, 255, 255, 0.015);
        border: 1px solid rgba(255, 255, 255, 0.04);
        border-radius: 12px;
        padding: 12px;
        text-align: center;
    }
    .metric-value {
        font-size: 1.5rem;
        font-weight: 700;
        color: #ffffff;
        background: linear-gradient(45deg, #ffffff, #94a3b8);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }
    .metric-value.anomaly {
        background: linear-gradient(45deg, #ff7e7e, #f43f5e);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }
    .metric-label {
        font-size: 0.65rem;
        color: #64748b !important;
        font-weight: 600;
        text-transform: uppercase;
        margin-top: 4px;
        letter-spacing: 0.03em;
    }
    
    .stTextInput input, .stNumberInput input {
        background-color: rgba(30, 41, 59, 0.5) !important;
        border: 1px solid rgba(255, 255, 255, 0.07) !important;
        color: #f8fafc !important;
        border-radius: 12px !important;
    }
    
    .stButton button {
        background: linear-gradient(135deg, #f43f5e, #a855f7) !important;
        color: #ffffff !important;
        border: none !important;
        border-radius: 12px !important;
        padding: 10px 24px !important;
        font-weight: 600 !important;
        box-shadow: 0 4px 15px rgba(244, 63, 94, 0.2) !important;
        transition: all 0.3s ease !important;
        width: 100%;
    }
    .stButton button:hover {
        transform: translateY(-1px) !important;
        box-shadow: 0 6px 20px rgba(244, 63, 94, 0.35) !important;
        background: linear-gradient(135deg, #ff5c77, #b66eff) !important;
    }
    
    .anomaly-tag {
        font-size: 0.7rem;
        font-weight: 600;
        background: rgba(244, 63, 94, 0.12);
        border: 1px solid rgba(244, 63, 94, 0.3);
        color: #f43f5e;
        padding: 2px 8px;
        border-radius: 9999px;
        margin-right: 4px;
        display: inline-block;
    }
    
    @keyframes pulseRadar {
        0% { transform: scale(0.9); opacity: 0.7; }
        100% { transform: scale(1.1); opacity: 1; }
    }
</style>
""", unsafe_allow_html=True)

# Embedded financial sample dataset text
SAMPLE_TX_DATASET = """# =====================================================================
# FINGUARD MOCK FINANCIAL TRANSACTION LOGS
# =====================================================================
# TxID | Sender | Receiver | Amount | Timestamp | Type
TX5001 | ACC_1001 | ACC_1002 | 150.00 | 2026-07-09T08:30:00 | Payment
TX5002 | ACC_1002 | ACC_1003 | 75.50 | 2026-07-09T09:00:00 | Payment
TX5003 | ACC_1004 | ACC_1005 | 1200.00 | 2026-07-09T09:15:22 | Transfer
TX5004 | ACC_1005 | CASH_DESK | 1100.00 | 2026-07-09T09:45:00 | Cash-Out
TX5005 | CASH_DESK | ACC_1006 | 5000.00 | 2026-07-09T10:00:10 | Deposit
TX5006 | ACC_1006 | ACC_1007 | 450.00 | 2026-07-09T11:12:00 | Payment
TX5007 | ACC_1007 | ACC_1001 | 250.00 | 2026-07-09T12:05:45 | Transfer
TX5008 | ACC_1008 | ACC_1009 | 890.00 | 2026-07-09T12:30:00 | Payment
TX5009 | ACC_1009 | CASH_DESK | 850.00 | 2026-07-09T12:45:00 | Cash-Out

# High-Value Suspicious Transactions
TX6001 | ACC_2001 | ACC_2002 | 15000.00 | 2026-07-09T13:00:00 | Transfer
TX6002 | ACC_2003 | ACC_2004 | 45000.00 | 2026-07-09T13:20:00 | Transfer
TX6003 | ACC_2004 | CASH_DESK | 43000.00 | 2026-07-09T13:40:00 | Cash-Out

# Velocity / Card-Drain Attack (ACC_3001 executing 4 transfers in under 5 minutes)
TX7001 | ACC_3001 | ACC_9999 | 500.00 | 2026-07-09T15:00:00 | Transfer
TX7002 | ACC_3001 | ACC_9998 | 650.00 | 2026-07-09T15:01:15 | Transfer
TX7003 | ACC_3001 | ACC_9997 | 700.00 | 2026-07-09T15:02:30 | Transfer
TX7004 | ACC_3001 | ACC_9996 | 550.00 | 2026-07-09T15:03:45 | Transfer

# Circular Layering Loop (ACC_4001 -> ACC_4002 -> ACC_4003 -> ACC_4001)
TX8001 | ACC_4001 | ACC_4002 | 9000.00 | 2026-07-09T16:00:00 | Transfer
TX8002 | ACC_4002 | ACC_4003 | 8950.00 | 2026-07-09T16:15:00 | Transfer
TX8003 | ACC_4003 | ACC_4001 | 8900.00 | 2026-07-09T16:30:00 | Transfer

# Second Loop
TX8004 | ACC_4004 | ACC_4005 | 2500.00 | 2026-07-09T17:00:00 | Transfer
TX8005 | ACC_4005 | ACC_4004 | 2480.00 | 2026-07-09T17:10:00 | Transfer

# Miscellaneous
TX9001 | ACC_1010 | ACC_1001 | 350.00 | 2026-07-09T18:00:00 | Payment
TX9002 | ACC_1001 | ACC_1011 | 90.00 | 2026-07-09T18:15:00 | Payment
TX9003 | ACC_1012 | ACC_1013 | 420.00 | 2026-07-09T19:00:00 | Transfer
TX9004 | ACC_1013 | CASH_DESK | 400.00 | 2026-07-09T19:30:00 | Cash-Out"""

# Initialize session state keys
if 'transactions' not in st.session_state:
    st.session_state.transactions = pd.DataFrame()
if 'selected_tx_id' not in st.session_state:
    st.session_state.selected_tx_id = None
if 'selected_account_id' not in st.session_state:
    st.session_state.selected_account_id = None
if 'physics_enabled' not in st.session_state:
    st.session_state.physics_enabled = True

# Helper functions
def parse_transaction_text(text):
    lines = text.split('\n')
    records = []
    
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
        
    # Reset flags
    df['suspicious'] = False
    df['flags'] = [list() for _ in range(len(df))]
    
    # Rule 1: High Value Threshold
    high_val_mask = df['Amount'] > val_threshold
    df.loc[high_val_mask, 'suspicious'] = True
    for idx in df[high_val_mask].index:
        df.at[idx, 'flags'].append(f"High Value: ${df.at[idx, 'Amount']:.2f} (> ${val_threshold:,.2f})")
        
    # Rule 2: Velocity Check (Multiple rapid transactions from same sender)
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
                # Flag all transactions inside this velocity window
                for k in range(i, j):
                    idx = indices[k]
                    df.at[idx, 'suspicious'] = True
                    # Prevent duplicate flags
                    v_flag = f"Velocity Alert: {count} tx in {vel_mins}m"
                    if v_flag not in df.at[idx, 'flags']:
                        df.at[idx, 'flags'].append(v_flag)
                        
    # Rule 3: Circular money laundering loops (nx.simple_cycles)
    # Build NetworkX graph
    G = nx.DiGraph()
    for _, row in df.iterrows():
        G.add_edge(row['Sender'], row['Receiver'])
        
    cycles = list(nx.simple_cycles(G))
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
                    # Ensure the entire cycle fits inside loop_mins window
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
                break # Stop checking other rotations for this cycle
                
    return df, flagged_loops

# Logo and Headers
col_logo, col_badge = st.columns([4, 1])
with col_logo:
    st.markdown("<h1 style='margin-bottom:0;'>🛡️ FinGuard</h1>", unsafe_allow_html=True)
    st.markdown("<p style='font-size:0.9rem; color:#64748b !important; margin-top:-5px;'>Anti-Money Laundering & Transaction Anomaly Analyzer</p>", unsafe_allow_html=True)
with col_badge:
    is_live = not st.session_state.transactions.empty
    status_class = "live" if is_live else "empty"
    status_lbl = "System Scan Active" if is_live else "System Standby"
    st.markdown(f"""
    <div style='text-align:right; margin-top:20px;'>
        <div class="status-badge">
            <span class="status-dot {status_class}"></span>
            <span style="color:#ffffff !important;">{status_lbl}</span>
        </div>
    </div>
    """, unsafe_allow_html=True)

# ----------------- SIDEBAR: CONTROLS & THRESHOLDS -----------------
with st.sidebar:
    st.markdown("### Transaction Database")
    
    # File Uploader with Hash checking
    uploaded_file = st.file_uploader("Upload Transaction Dataset (.txt)", type=["txt"])
    if uploaded_file is not None:
        file_bytes = uploaded_file.getvalue()
        file_hash = hash(file_bytes)
        if 'loaded_file_hash' not in st.session_state or st.session_state.loaded_file_hash != file_hash:
            st.session_state.loaded_file_hash = file_hash
            file_content = file_bytes.decode("utf-8")
            st.session_state.transactions = parse_transaction_text(file_content)
            st.session_state.selected_tx_id = None
            st.session_state.selected_account_id = None
            st.success("Transaction log imported!")
            
    col1, col2 = st.columns([1, 1])
    with col1:
        if st.button("Load Sample"):
            st.session_state.transactions = parse_transaction_text(SAMPLE_TX_DATASET)
            st.session_state.selected_tx_id = None
            st.session_state.selected_account_id = None
            if 'loaded_file_hash' in st.session_state:
                del st.session_state.loaded_file_hash
            st.success("Sample transaction log loaded!")
    with col2:
        st.download_button(
            label="Download Template",
            data=SAMPLE_TX_DATASET,
            file_name="finguard_template.txt",
            mime="text/plain"
        )
        
    if not st.session_state.transactions.empty:
        st.markdown("---")
        st.markdown("### Detection Thresholds")
        
        val_threshold = st.slider("High-Value Limit ($)", min_value=1000, max_value=50000, value=10000, step=1000)
        
        st.markdown("**Velocity Settings**")
        col_c, col_m = st.columns([1, 1])
        with col_c:
            vel_count = st.number_input("Tx Count Limit", min_value=2, max_value=10, value=3)
        with col_m:
            vel_mins = st.number_input("Window (Mins)", min_value=1, max_value=60, value=5)
            
        loop_mins = st.slider("Circular Loop Window (Mins)", min_value=5, max_value=240, value=60)
        
        st.session_state.transactions, flagged_loops = run_anomaly_rules(
            st.session_state.transactions, val_threshold, vel_count, vel_mins, loop_mins
        )
        
        st.markdown("---")
        st.markdown("### Graph Visual Options")
        physics_check = st.checkbox("Enable Physics", value=st.session_state.physics_enabled)
        st.session_state.physics_enabled = physics_check

# ----------------- MAIN VIEW -----------------
if st.session_state.transactions.empty:
    st.markdown("""
    <div class="glass-card" style="text-align:center; padding: 60px 40px; margin-top:30px;">
        <div style="font-size:3rem; margin-bottom:15px;">🛡️</div>
        <h3>FinGuard Transaction Scan Engine</h3>
        <p style="max-width:550px; margin: 0 auto 20px auto; color:#64748b !important;">
            Upload transaction logs or load our built-in sample data to identify potential laundering loops, velocity attacks, or high-value transfers.
        </p>
    </div>
    """, unsafe_allow_html=True)
else:
    df = st.session_state.transactions
    
    # Calculate global metrics
    total_tx = len(df)
    flagged_df = df[df['suspicious']]
    anomalies_count = len(flagged_df)
    total_volume = df['Amount'].sum()
    unique_acc = len(set(df['Sender']).union(set(df['Receiver'])))
    
    # 4 metrics grid
    st.markdown(f"""
    <div style="display:grid; grid-template-columns: repeat(4, 1fr); gap:12px; margin-bottom:20px;">
        <div class="metric-box">
            <div class="metric-value">{total_tx}</div>
            <div class="metric-label">Processed Logs</div>
        </div>
        <div class="metric-box">
            <div class="metric-value anomaly">{anomalies_count}</div>
            <div class="metric-label">Detected Anomalies</div>
        </div>
        <div class="metric-box">
            <div class="metric-value">${total_volume:,.2f}</div>
            <div class="metric-label">Total Volume</div>
        </div>
        <div class="metric-box">
            <div class="metric-value">{unique_acc}</div>
            <div class="metric-label">Monitored Accounts</div>
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    col_left, col_right = st.columns([4, 5])
    
    # ----------------- LEFT SIDE: SCAN FINDINGS & SEARCH -----------------
    with col_left:
        
        # Flagged suspicious transactions section
        st.markdown("<div class='glass-card'>", unsafe_allow_html=True)
        st.markdown("<h3>⚠️ Detected Anomalies</h3>", unsafe_allow_html=True)
        
        if flagged_df.empty:
            st.success("No anomalies detected based on active thresholds!")
        else:
            # Display anomalous transactions table
            display_cols = ['TxID', 'Sender', 'Receiver', 'Amount', 'Type']
            st.dataframe(
                flagged_df[display_cols].style.format({'Amount': '${:,.2f}'}),
                use_container_width=True,
                height=220
            )
            
            # Select anomaly to inspect
            sel_anomaly_id = st.selectbox(
                "Inspect flagged transaction details:",
                options=flagged_df['TxID'].tolist(),
                format_func=lambda x: f"{x} (${flagged_df[flagged_df['TxID'] == x]['Amount'].values[0]:,.2f})"
            )
            
            if sel_anomaly_id:
                tx_info = flagged_df[flagged_df['TxID'] == sel_anomaly_id].iloc[0]
                st.session_state.selected_tx_id = sel_anomaly_id
                
                st.markdown("#### Flag Details")
                st.markdown(f"**Sender:** `{tx_info['Sender']}` ➡️ **Receiver:** `{tx_info['Receiver']}`")
                st.markdown(f"**Timestamp:** `{tx_info['Timestamp']}` | **Type:** `{tx_info['Type']}`")
                
                flags_html = "".join([f"<span class='anomaly-tag'>{flag}</span>" for flag in tx_info['flags']])
                st.markdown(flags_html, unsafe_allow_html=True)
                
        st.markdown("</div>", unsafe_allow_html=True)
        
        # Transaction search and filter module
        st.markdown("<div class='glass-card'>", unsafe_allow_html=True)
        st.markdown("<h3>🔍 Transaction Registry</h3>", unsafe_allow_html=True)
        
        search_acc = st.text_input("Filter by Account ID (Sender/Receiver):", key="search_acc").strip()
        type_filter = st.multiselect("Filter by Type:", options=list(df['Type'].unique()), default=list(df['Type'].unique()))
        
        filtered_df = df[df['Type'].isin(type_filter)]
        if search_acc:
            filtered_df = filtered_df[
                (filtered_df['Sender'].str.contains(search_acc, case=False)) | 
                (filtered_df['Receiver'].str.contains(search_acc, case=False))
            ]
            
        st.dataframe(
            filtered_df[['TxID', 'Sender', 'Receiver', 'Amount', 'Timestamp', 'Type', 'suspicious']].style.format({'Amount': '${:,.2f}'}),
            use_container_width=True,
            height=250
        )
        st.markdown("</div>", unsafe_allow_html=True)
        
    # ----------------- RIGHT SIDE: NETWORK VISUALIZATION & CHARTS -----------------
    with col_right:
        st.markdown("### Directed Transaction Flow Graph")
        
        # Initialize DiGraph
        DiG = nx.DiGraph()
        for _, row in df.iterrows():
            sender = row['Sender']
            receiver = row['Receiver']
            # Sum transacted amounts on nodes
            DiG.add_node(sender, volume=DiG.nodes.get(sender, {}).get('volume', 0) + row['Amount'], suspicious=False)
            DiG.add_node(receiver, volume=DiG.nodes.get(receiver, {}).get('volume', 0) + row['Amount'], suspicious=False)
            
            # Map edge details
            edge_key = (sender, receiver)
            if DiG.has_edge(*edge_key):
                DiG[sender][receiver]['amount'] += row['Amount']
                if row['suspicious']:
                    DiG[sender][receiver]['suspicious'] = True
            else:
                DiG.add_edge(sender, receiver, amount=row['Amount'], suspicious=row['suspicious'])
                
        # Flag nodes that participate in suspicious transactions
        for _, row in flagged_df.iterrows():
            DiG.nodes[row['Sender']]['suspicious'] = True
            DiG.nodes[row['Receiver']]['suspicious'] = True
            
        # Build Pyvis directed graph
        net = Network(height="480px", width="100%", bgcolor="#070a11", font_color="#e2e8f0", directed=True)
        
        # Color palettes
        c_normal_node = '#3b82f6' # Blue
        c_suspicious_node = '#f43f5e' # Red
        c_normal_edge = 'rgba(255, 255, 255, 0.15)'
        c_suspicious_edge = 'rgba(244, 63, 94, 0.8)' # Red edge
        
        for node_id in DiG.nodes:
            node_data = DiG.nodes[node_id]
            is_suspicious = node_data['suspicious']
            
            vol = node_data['volume']
            # Scale node size logarithmically to prevent extreme variations
            size = int(15 + np.log1p(vol) * 2)
            
            color = c_suspicious_node if is_suspicious else c_normal_node
            border_color = '#ffa4b0' if is_suspicious else '#93c5fd'
            
            # Highlight selected node if user is inspecting
            if st.session_state.selected_tx_id:
                sel_row = flagged_df[flagged_df['TxID'] == st.session_state.selected_tx_id].iloc[0]
                if node_id == sel_row['Sender'] or node_id == sel_row['Receiver']:
                    size += 12
                    border_color = '#ffffff'
                    
            tooltip = f"<b>Account:</b> {node_id}<br><b>Total Transacted:</b> ${vol:,.2f}<br><b>Status:</b> {'SUSPICIOUS' if is_suspicious else 'Normal'}"
            net.add_node(
                node_id,
                label=node_id,
                title=tooltip,
                shape='dot',
                size=size,
                color=color,
                borderWidth=2,
                font={'color': '#f1f5f9', 'face': 'Outfit', 'size': 11}
            )
            
        for u, v, data in DiG.edges(data=True):
            is_suspicious_edge = data['suspicious']
            color = c_suspicious_edge if is_suspicious_edge else c_normal_edge
            width = min(8.0, 1.0 + np.log1p(data['amount']) / 2.0)
            
            net.add_edge(
                u, v,
                width=width,
                color={'color': color, 'highlight': '#ffffff'},
                title=f"Flow: ${data['amount']:,.2f}"
            )
            
        net.toggle_physics(st.session_state.physics_enabled)
        
        net.set_options("""
        var options = {
          "physics": {
            "barnesHut": {
              "gravitationalConstant": -2000,
              "centralGravity": 0.3,
              "springLength": 95,
              "springConstant": 0.04
            }
          },
          "interaction": {
            "hover": true,
            "zoomView": true,
            "dragView": true
          },
          "edges": {
            "smooth": {
              "type": "continuous",
              "roundness": 0.25
            }
          }
        }
        """)
        
        # Render Pyvis Network HTML inside temp folder and read it to embed
        try:
            with tempfile.TemporaryDirectory() as tmp_dir:
                tmp_path = os.path.join(tmp_dir, "network_dir.html")
                net.write_html(tmp_path)
                with open(tmp_path, "r", encoding="utf-8") as f:
                    html_content = f.read()
            st.components.v1.html(html_content, height=480)
        except Exception as e:
            st.error(f"Error rendering connection graph: {e}")
            
        st.markdown("""
        <div style='display:flex; gap:12px; margin-top:-10px; margin-bottom:15px;'>
            <div style='display:flex; align-items:center; gap:6px; font-size:0.75rem;'>
                <span style='width:10px; height:10px; border-radius:50%; background:#3b82f6; display:inline-block;'></span>
                <span>Normal Account</span>
            </div>
            <div style='display:flex; align-items:center; gap:6px; font-size:0.75rem;'>
                <span style='width:10px; height:10px; border-radius:50%; background:#f43f5e; display:inline-block;'></span>
                <span>Suspicious Account (Involved in Flags)</span>
            </div>
            <div style='display:flex; align-items:center; gap:6px; font-size:0.75rem;'>
                <span style='width:12px; height:2px; background:rgba(244,63,94,0.8); display:inline-block;'></span>
                <span>Suspicious Fund Flow</span>
            </div>
        </div>
        """, unsafe_allow_html=True)
        
        # Analytics Charts: Time & Type distribution
        col_c1, col_c2 = st.columns([1, 1])
        with col_c1:
            # Transaction Type distribution Plotly bar
            type_counts = df['Type'].value_counts().reset_index()
            type_counts.columns = ['Type', 'Count']
            fig_type = px.bar(
                type_counts, x='Type', y='Count', 
                title='Transaction Count by Type',
                color='Type', color_discrete_sequence=px.colors.sequential.Sunsetdark
            )
            fig_type.update_layout(
                paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
                font_color='#cbd5e1', title_font_color='#ffffff',
                margin=dict(l=10, r=10, t=30, b=10), height=230, showlegend=False
            )
            fig_type.update_xaxes(showgrid=False)
            fig_type.update_yaxes(showgrid=True, gridcolor='rgba(255,255,255,0.05)')
            st.plotly_chart(fig_type, use_container_width=True)
            
        with col_c2:
            # Transaction Timeline histogram
            fig_time = px.histogram(
                df, x='Timestamp', y='Amount', histfunc='sum',
                title='Fund Volumes Over Timeline',
                color_discrete_sequence=['#a855f7']
            )
            fig_time.update_layout(
                paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)',
                font_color='#cbd5e1', title_font_color='#ffffff',
                margin=dict(l=10, r=10, t=30, b=10), height=230
            )
            fig_time.update_xaxes(showgrid=False)
            fig_time.update_yaxes(showgrid=True, gridcolor='rgba(255,255,255,0.05)')
            st.plotly_chart(fig_time, use_container_width=True)
            
        if st.button("Reset Inspection"):
            st.session_state.selected_tx_id = None
            st.session_state.selected_account_id = None
            st.rerun()
