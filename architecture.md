# Architecture Document: Retail AI Assistant

## Overview
The Retail AI Assistant is a specialized agentic system designed to handle two distinct business roles: **Personal Shopper** (Revenue) and **Customer Support Assistant** (Operations). It utilizes a state-of-the-art Large Language Model (LLM) integrated with a structured tool-calling framework to provide data-driven recommendations and policy-compliant support decisions.

## Agent Architecture
We utilize **LangGraph** to build a cyclic state machine that governs the agent's reasoning loop.

### 1. Topology
The graph follows a "ReAct" pattern with a specialized routing step:
- **Router Node**: Classifies the incoming user intent into "Shopping" or "Support". This intent is passed as a "System Hint" to the LLM to sharpen its focus.
- **Manual/Auto Routing**: Users can explicitly select a role (Shopper/Support) or stay in "Auto" mode where the AI classifies intent and routes accordingly.
- **Strict Role Separation**: When a specific role is selected, the agent is restricted to its specialized tool set (e.g., Shoppers cannot access return evaluators), ensuring zero role bleeding.
- **Agent Node**: The central reasoning unit. It receives the conversation history, the system prompt, and any tool outputs. It decides whether to call a tool or respond to the user.
- **Tool Node**: Executes the specific tools requested by the LLM (e.g., searching products or evaluating returns).

### 2. Hallucination Minimization
To ensure the system remains grounded in "Real World" data, we implement several safety layers:
- **Strict Pydantic Schemas**: Every tool defines a rigorous input schema. The LLM cannot "guess" arguments; it must provide valid identifiers or filters.
- **Data-First Prompts**: The system prompt explicitly forbids the agent from fabricating information. If a tool returns `NOT_FOUND`, the agent must report exactly that.
- **Structured Tool Outputs**: Tools return JSON-formatted data directly from the CSV services. The LLM serves as a "reasoner" over this data, not a primary source.
- **Tool-Only Retrieval**: The agent is instructed to *never* assume product availability or order status without calling the respective tool.

### 3. Tool Selection Logic
The LLM selects tools based on the semantic mapping between the user's query and the tool descriptions:
- **search_products**: Selected when the user describes preferences (size, price, style).
- **get_product**: Selected when a specific ID is mentioned to get deep details.
- **get_order**: Used to verify existence and basic details of a transaction.
- **evaluate_return**: The primary tool for support queries; it encapsulates complex business logic (policy + order + product) to ensure consistent decision-making.

## Business Logic
- **Stock Awareness**: The `InventoryService` dynamically calculates stock at the size level. If a user asks for "Size 8", the tool filters out any product with 0 stock in that specific size.
- **Policy Compliance**: Instead of letting the LLM "interpret" the return policy (which leads to variation), we encoded the policy into a dedicated `PolicyService`. The LLM receives the result of this service, ensuring the decision is 100% compliant with the `policy.txt` rules.

## Design Decisions
- **Decoupled Services**: Inventory, Orders, and Policies are handled by separate Python services. This allows the data layer to be swapped (e.g., from CSV to SQL) without affecting the agent logic.
- **Groq Integration**: Using Groq's `llama-3.3-70b-versatile` ensures extremely low latency (high tokens/sec), which is critical for a "live" customer interaction experience.
