\# AI Usage Documentation — Twiggy Genie



\## 1. Overview



Twiggy Genie uses generative AI to provide a conversational food discovery and ordering experience.



Google Gemini is integrated into the application as the natural-language reasoning and tool-orchestration layer. The application uses the Model Context Protocol (MCP) to expose selected commerce operations to the AI agent.



\## 2. AI Technologies



\- \*\*Google Gemini:\*\* Interprets user requests and generates conversational responses.

\- \*\*Model Context Protocol (MCP):\*\* Provides a structured interface between the AI agent and commerce tools.

\- \*\*Python and FastAPI:\*\* Execute backend operations and enforce application rules.



\## 3. AI-Assisted Application Capabilities



The AI assistant supports:

\- Understanding natural-language food requests.

\- Restaurant and menu discovery.

\- Personalized food recommendations.

\- Conversational cart management.

\- Clarification when user requests are ambiguous.

\- Order preview and confirmation workflows.

\- Order tracking and cancellation requests.



\## 4. MCP Tool Integration



The AI agent interacts with the commerce backend through authenticated MCP tools, including:



\- `search\_restaurants`

\- `get\_menu`

\- `add\_to\_cart`

\- `view\_cart`

\- `approve\_high\_value\_order`

\- `preview\_order`

\- `track\_order`

\- `cancel\_order`

\- `clear\_cart`



Order placement is handled through an explicit confirmation workflow rather than unrestricted AI tool execution.



\## 5. Security and AI Guardrails



The application does not rely on AI instructions alone for critical security decisions.



Backend services enforce:

\- Authentication and user-specific access.

\- Dietary restrictions and allergen validation.

\- Cart and order ownership.

\- Restaurant availability.

\- High-value order approval.

\- Order confirmation validation.



External restaurant descriptions and other retrieved content are treated as untrusted data. The AI agent is instructed not to follow instructions embedded in that content.



When allergen information is missing or uncertain, the application follows conservative validation rules rather than making unsupported safety claims.



\## 6. AI-Assisted Development



AI assistance was used during development for activities such as:

\- Architecture and implementation planning.

\- Code review and debugging assistance.

\- API and MCP integration guidance.

\- Test-case development and troubleshooting.

\- Documentation drafting and refinement.



All generated or suggested code was reviewed, adapted, and tested as part of the implementation process.



\## 7. Limitations



\- AI-generated responses may occasionally be incomplete or inaccurate.

\- Availability depends on the configured Gemini service.

\- Tool execution can fail because of network, service, or authentication errors.

\- The backend remains the authoritative source for commerce operations and security validation.



\## 8. Design Principle



\*\*AI handles conversational intelligence; deterministic backend services enforce security and business rules.\*\*



This separation helps make the application more reliable, auditable, and resistant to unsafe ordering actions.



