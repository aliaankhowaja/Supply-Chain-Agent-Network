import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
import httpx
import asyncio
from datetime import datetime
import json

import sys
sys.path.insert(0, "/home/ali/Desktop/hacknation/8. One Click AI")
from src.graph.supply_graph import build_ferrari_supply_graph, SupplyChainGraph
from src.config import REGISTRY_URL

st.set_page_config(
    page_title="One Click AI - Supply Chain Dashboard",
    page_icon="🚗",
    layout="wide"
)

st.title("🚗 One Click AI - Supply Chain Coordination")
st.markdown("### Autonomous Multi-Agent Supply Chain Network")

def fetch_registry_data():
    try:
        with httpx.Client(timeout=5) as client:
            agents = client.get(f"{REGISTRY_URL}/agents").json()
            messages = client.get(f"{REGISTRY_URL}/messages").json()
            health = client.get(f"{REGISTRY_URL}/health").json()
            return {"agents": agents, "messages": messages, "health": health}
    except:
        return None

def create_network_graph(graph: SupplyChainGraph):
    plotly_data = graph.to_plotly()
    
    edge_trace = go.Scatter(
        x=plotly_data["edge_trace"]["x"],
        y=plotly_data["edge_trace"]["y"],
        line=dict(width=2, color="#888"),
        hoverinfo="none",
        mode="lines"
    )
    
    node_trace = go.Scatter(
        x=plotly_data["node_trace"]["x"],
        y=plotly_data["node_trace"]["y"],
        mode="markers+text",
        hoverinfo="text",
        text=[t.split("<br>")[0] for t in plotly_data["node_trace"]["text"]],
        textposition="top center",
        hovertext=plotly_data["node_trace"]["text"],
        marker=dict(
            size=30,
            color=plotly_data["node_trace"]["color"],
            line=dict(width=2, color="white")
        )
    )
    
    fig = go.Figure(
        data=[edge_trace, node_trace],
        layout=go.Layout(
            title="Supply Chain Agent Network",
            showlegend=False,
            hovermode="closest",
            xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
            yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
            height=500
        )
    )
    return fig

def create_message_timeline(messages):
    if not messages:
        return None
    
    df = pd.DataFrame(messages)
    if "logged_at" in df.columns:
        df["logged_at"] = pd.to_datetime(df["logged_at"])
        df = df.sort_values("logged_at")
    
    fig = px.scatter(
        df,
        x="logged_at" if "logged_at" in df.columns else df.index,
        y="intent" if "intent" in df.columns else "type",
        color="intent" if "intent" in df.columns else None,
        hover_data=["sender_id", "receiver_id"] if "sender_id" in df.columns else None,
        title="Message Timeline"
    )
    return fig

tab1, tab2, tab3, tab4 = st.tabs(["Network View", "Live Status", "Purchase Demo", "Analytics"])

with tab1:
    st.subheader("Supply Chain Network Visualization")
    
    graph = build_ferrari_supply_graph()
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        fig = create_network_graph(graph)
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.markdown("#### Network Statistics")
        stats = graph.to_dict()["stats"]
        
        st.metric("Total Nodes", stats["node_count"])
        st.metric("Total Connections", stats["edge_count"])
        
        st.markdown("#### Risk Assessment")
        risk = stats["risk"]
        risk_color = "🔴" if risk["high_risk"] else "🟢"
        st.write(f"{risk_color} Risk Level: {'High' if risk['high_risk'] else 'Normal'}")
        st.write(f"Supplier Count: {risk['supplier_count']}")
        
        st.markdown("#### Regional Distribution")
        for region, count in risk["regional_distribution"].items():
            st.write(f"  {region}: {count} suppliers")
    
    st.markdown("#### Potential Bottlenecks")
    bottlenecks = stats["bottlenecks"]
    if bottlenecks:
        bottleneck_df = pd.DataFrame(bottlenecks, columns=["Node", "Centrality Score"])
        st.dataframe(bottleneck_df)

with tab2:
    st.subheader("Live Agent Status")
    
    if st.button("🔄 Refresh Status"):
        st.rerun()
    
    data = fetch_registry_data()
    
    if data:
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric("Total Agents", data["health"]["total_agents"])
        with col2:
            st.metric("Healthy Agents", data["health"]["healthy_agents"])
        with col3:
            st.metric("Stale Agents", data["health"]["stale_agents"])
        
        st.markdown("#### Registered Agents")
        
        if data["agents"]:
            agents_df = pd.DataFrame([
                {
                    "Name": a["name"],
                    "Role": a["role"],
                    "Region": a["region"],
                    "Capabilities": ", ".join(a["capabilities"][:3]),
                    "Endpoint": a["endpoint"]
                }
                for a in data["agents"]
            ])
            st.dataframe(agents_df, use_container_width=True)
        else:
            st.info("No agents currently registered. Start the agents first.")
        
        st.markdown("#### Recent Messages")
        if data["messages"]:
            msg_fig = create_message_timeline(data["messages"])
            if msg_fig:
                st.plotly_chart(msg_fig, use_container_width=True)
            
            st.dataframe(pd.DataFrame(data["messages"][-10:]), use_container_width=True)
        else:
            st.info("No messages logged yet.")
    else:
        st.warning("Could not connect to registry service. Make sure it's running on port 8000.")
        st.code("python -m src.registry.server", language="bash")

with tab3:
    st.subheader("🚗 One-Click Ferrari Purchase Demo")
    
    st.markdown("""
    This demonstrates the autonomous procurement cascade:
    1. **Discovery**: Find manufacturers, suppliers, logistics providers
    2. **Quote Collection**: Request quotes from all relevant suppliers
    3. **Negotiation**: AI agents negotiate prices
    4. **Logistics Planning**: Coordinate shipping from multiple sources
    5. **Execution Plan**: Generate complete procurement plan
    """)
    
    col1, col2 = st.columns(2)
    
    with col1:
        product = st.selectbox("Product", ["ferrari_488", "ferrari_sf90"])
        quantity = st.number_input("Quantity", min_value=1, max_value=10, value=1)
    
    with col2:
        destination = st.selectbox("Destination", ["EU", "NA", "APAC"])
    
    if st.button("🛒 Execute One-Click Purchase", type="primary"):
        st.markdown("### Execution Progress")
        
        progress = st.progress(0)
        status = st.empty()
        
        steps = [
            "Discovering manufacturer agents...",
            "Getting component requirements...",
            "Discovering supplier agents...",
            "Collecting quotes from suppliers...",
            "Negotiating prices...",
            "Discovering logistics providers...",
            "Getting logistics quotes...",
            "Generating execution plan..."
        ]
        
        for i, step in enumerate(steps):
            status.write(f"⏳ {step}")
            progress.progress((i + 1) / len(steps))
            import time
            time.sleep(0.5)
        
        status.write("✅ Procurement plan generated!")
        
        try:
            with httpx.Client(timeout=500) as client:
                response = client.post(
                    "http://localhost:8001/purchase",
                    json={"product": product, "quantity": quantity, "destination": destination}
                )
                result = response.json()
                
                st.success("Procurement Plan Complete!")
                
                col1, col2, col3 = st.columns(3)
                with col1:
                    st.metric("Total Cost", f"${result.get('total_cost', 0):,.2f}")
                with col2:
                    st.metric("Timeline", f"{result.get('estimated_timeline_days', 0)} days")
                with col3:
                    risk = result.get("risk_assessment", {})
                    st.metric("Risk Level", risk.get("overall_risk_level", "unknown").upper())
                
                with st.expander("View Full Report"):
                    st.json(result)
        
        except Exception as e:
            st.error(f"Could not connect to procurement agent. Make sure all agents are running.")
            st.code("python -m src.launcher", language="bash")
            
            st.markdown("### Simulated Result")
            st.json({
                "intent": f"One-click purchase: {product} x{quantity}",
                "total_cost": 285000 * quantity,
                "estimated_timeline_days": 45,
                "risk_assessment": {"overall_risk_level": "low"},
                "agents_involved": [
                    "AutoProcure AI", "PowerTrain Industries", 
                    "TechDrive Electronics", "BodyWorks Italia",
                    "GlobalFreight Solutions", "Ferrari Manufacturing"
                ]
            })

with tab4:
    st.subheader("Supply Chain Analytics")
    
    graph = build_ferrari_supply_graph()
    graph_data = graph.to_dict()
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("#### Node Distribution by Type")
        nodes = graph_data["nodes"]
        type_counts = {}
        for n in nodes:
            t = n.get("node_type", "unknown")
            type_counts[t] = type_counts.get(t, 0) + 1
        
        fig = px.pie(
            values=list(type_counts.values()),
            names=list(type_counts.keys()),
            title="Node Types"
        )
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.markdown("#### Agent Distribution by Role")
        role_counts = {}
        for n in nodes:
            if n.get("node_type") == "agent":
                r = n.get("role", "unknown")
                role_counts[r] = role_counts.get(r, 0) + 1
        
        fig = px.bar(
            x=list(role_counts.keys()),
            y=list(role_counts.values()),
            title="Agents by Role"
        )
        st.plotly_chart(fig, use_container_width=True)
    
    st.markdown("#### Edge Analysis")
    edges = graph_data["edges"]
    edge_types = {}
    for e in edges:
        t = e.get("edge_type", "unknown")
        edge_types[t] = edge_types.get(t, 0) + 1
    
    fig = px.bar(
        x=list(edge_types.keys()),
        y=list(edge_types.values()),
        title="Relationships by Type",
        color=list(edge_types.keys())
    )
    st.plotly_chart(fig, use_container_width=True)
    
    st.markdown("#### Network Centrality Analysis")
    bottlenecks = graph_data["stats"]["bottlenecks"]
    if bottlenecks:
        fig = px.bar(
            x=[b[0] for b in bottlenecks],
            y=[b[1] for b in bottlenecks],
            title="Betweenness Centrality (Higher = More Critical)",
            labels={"x": "Node", "y": "Centrality Score"}
        )
        st.plotly_chart(fig, use_container_width=True)

st.sidebar.markdown("## Quick Actions")

if st.sidebar.button("Start All Services"):
    st.sidebar.code("""
# Terminal 1: Registry
python -m src.registry.server

# Terminal 2: All Agents
python -m src.launcher
    """)

if st.sidebar.button("Run Demo"):
    st.sidebar.code("python -m src.demo.ferrari_procurement")

st.sidebar.markdown("---")
st.sidebar.markdown("## Architecture")
st.sidebar.markdown("""
- **Registry**: DNS-like agent discovery
- **Procurement**: Orchestration agent
- **Suppliers**: Component providers
- **Logistics**: Shipping coordination
- **Manufacturer**: Assembly operations
- **Retailer**: Customer interface
""")

st.sidebar.markdown("---")
st.sidebar.markdown("Built with NANDA-inspired architecture")
