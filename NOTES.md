\# Twiggy Genie — Technical Notes



\## 1. Project Overview



Twiggy Genie is an AI-powered food ordering assistant developed for India AI Open Round 2.



It combines a React frontend, FastAPI commerce backend, PostgreSQL database, Google Gemini, and an authenticated MCP server.



The primary design goal is to support natural-language food discovery and ordering while keeping important business rules and security checks in the backend.



\## 2. Architecture Decisions



\### Frontend

\- React with TypeScript and Vite.

\- Axios for backend communication.

\- JWT-based authenticated API requests.

\- Conversational assistant interface with visible tool activity.

\- Cart and order confirmation workflows.



\### Backend

\- FastAPI for REST endpoints.

\- SQLAlchemy for database operations.

\- PostgreSQL for persistent application data.

\- Service-layer separation for commerce and agent functionality.

\- JWT authentication for protected operations.



\### AI and MCP

\- Google Gemini handles natural-language understanding and tool orchestration.

\- MCP exposes selected commerce operations to the agent.

\- MCP communication uses authenticated requests.

\- The backend validates operations rather than trusting AI-generated decisions.



\## 3. Commerce Workflows



The application supports:



1\. User registration and authentication.

2\. Restaurant discovery.

3\. Menu retrieval.

4\. Cart creation and modification.

5\. Order preview.

6\. High-value order approval.

7\. Explicit order confirmation.

8\. Order tracking and cancellation.



Order placement is separated from the AI agent's unrestricted tool execution and requires a valid confirmation workflow.



\## 4. Security Decisions



Important safeguards include:



\- JWT-based authentication.

\- User-specific cart and order ownership.

\- Authenticated MCP user context.

\- Server-side dietary restriction enforcement.

\- Conservative allergen validation.

\- Restaurant availability checks.

\- Explicit cart-clearing requests.

\- High-value approval bound to the user

