

\# Twiggy Genie — System Architecture



\## 1. Overview



Twiggy Genie is an AI-powered food discovery and ordering platform built around an authenticated commerce API, a Gemini-powered conversational agent, and a remote MCP server.



The system connects a React frontend to a FastAPI backend. The backend coordinates user authentication, commerce operations, AI agent requests, and secure MCP tool execution.



\## 2. Architecture Diagram



```mermaid

flowchart LR

&#x20;   U\["User"]



&#x20;   subgraph FRONTEND\["Frontend — React + TypeScript + Vite"]

&#x20;       UI\["Web Application"]

&#x20;       CHAT\["AI Assistant"]

&#x20;       CART\["Cart and Checkout"]

&#x20;   end



&#x20;   subgraph BACKEND\["Backend — FastAPI :8000"]

&#x20;       API\["REST API"]

&#x20;       AUTH\["Authentication and JWT"]

&#x20;       AGENT\["AI Agent Service"]

&#x20;       COMMERCE\["Commerce Services"]

&#x20;       GUARD\["Business Rules and Guardrails"]

&#x20;   end



&#x20;   GEMINI\["Google Gemini API"]



&#x20;   subgraph MCP\["Remote MCP Server — Streamable HTTP :8001"]

&#x20;       MCPAUTH\["Bearer Authentication"]

&#x20;       TOOLS\["MCP Tools"]

&#x20;   end



&#x20;   DB\[("PostgreSQL Database")]



&#x20;   U --> UI

&#x20;   UI --> CHAT

&#x20;   UI --> CART



&#x20;   CHAT -->|"Authenticated agent request"| API

&#x20;   CART -->|"Authenticated REST requests"| API



&#x20;   API --> AUTH

&#x20;   API --> AGENT

&#x20;   API --> COMMERCE



&#x20;   AGENT <-->|"Model requests and responses"| GEMINI

&#x20;   AGENT <-->|"Authenticated MCP session"| MCPAUTH



&#x20;   MCPAUTH --> TOOLS

&#x20;   TOOLS --> COMMERCE



&#x20;   COMMERCE --> GUARD

&#x20;   GUARD --> DB



&#x20;   API -->|"Response"| UI

&#x20;   AGENT -->|"Reply and tool activity"| API

```



\## 3. Main Components



\### Frontend

\- React and TypeScript application built with Vite.

\- User registration and login.

\- Restaurant discovery and menu browsing.

\- Conversational AI ordering interface.

\- Cart management and checkout.

\- Order preview and explicit confirmation.



\### FastAPI Backend

\- Handles REST API requests.

\- Validates JWT authentication.

\- Coordinates commerce and AI services.

\- Enforces user-specific access and business rules.

\- Communicates with the PostgreSQL database.



\### AI Agent Service

\- Integrates with Google Gemini.

\- Interprets natural-language food requests.

\- Selects appropriate MCP tools.

\- Uses tool results to formulate responses.

\- Applies tool limits, retries, and ordering restrictions.



\### MCP Server

\- Exposes commerce functionality through Streamable HTTP.

\- Uses bearer authentication.

\- Provides restaurant search, menu retrieval, cart operations, order preview, tracking, and cancellation tools.

\- Executes operations using authenticated user context.



\### PostgreSQL Database

\- Stores users and dietary profiles.

\- Stores restaurants and dishes.

\- Stores carts and cart items.

\- Stores orders and order-related records.

\- Stores high-value order approval records.



\## 4. Authentication and Request Flow



1\. A user registers or logs in through the frontend.

2\. The backend validates credentials and issues a JWT.

3\. The frontend uses the token for authenticated API requests.

4\. The AI agent establishes an authenticated MCP connection.

5\. The MCP server validates the bearer token and establishes user context.

6\. Commerce operations are executed with user-specific access controls.



\## 5. AI Ordering Workflow



1\. The user submits a natural-language request.

2\. The FastAPI backend forwards it to the AI agent service.

3\. Gemini interprets the request and selects an available tool.

4\. The agent invokes the authenticated MCP server.

5\. The MCP tool calls the relevant commerce service.

6\. The commerce service validates the request and accesses PostgreSQL.

7\. Tool results are returned to the agent.

8\. The agent generates a response for the frontend.



\## 6. Order Confirmation and Safety



\- Restaurant and menu information is verified through tools.

\- Dietary restrictions and allergen constraints are enforced.

\- Cart operations are scoped to the authenticated user.

\- A cart is not cleared without an explicit user request.

\- Order preview happens before order placement.

\- Order placement requires explicit user confirmation.

\- High-value orders require a separate approval process.

\- Sensitive confirmation and approval identifiers are not exposed to the language model.



\## 7. Technology Stack



| Layer | Technology |

|---|---|

| Frontend | React, TypeScript, Vite |

| Backend | Python, FastAPI |

| AI Model | Google Gemini |

| Tool Integration | Model Context Protocol (MCP) |

| MCP Transport | Streamable HTTP |

| Database | PostgreSQL |

| Authentication | JWT and bearer tokens |

| API Communication | HTTP / REST |



\## 8. Design Principles



\- Authentication and user isolation.

\- Server-side enforcement of business rules.

\- Tool-based verification instead of unsupported claims.

\- Explicit confirmation for consequential actions.

\- Conservative handling of uncertain allergen information.

\- Separation of frontend, backend, AI, and commerce responsibilities.

\- Controlled access to MCP tools.



