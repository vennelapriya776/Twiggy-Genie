\# Twiggy Genie 🍽️



\### AI-Powered Food Ordering Assistant | India AI Open – Round 2



Twiggy Genie is an AI-powered food ordering platform that combines a conversational AI assistant, a commerce backend, and the Model Context Protocol (MCP) to make food discovery and ordering more intelligent, personalized, and secure.



Users can discover restaurants, explore menus, manage their carts, receive personalized recommendations, preview orders, and confirm purchases through a conversational interface.



The platform uses Gemini for natural-language understanding and tool orchestration, while the backend enforces authentication, dietary preferences, allergen restrictions, cart ownership, and order confirmation rules.



\---



\## Key Features



\- \*\*Conversational AI ordering:\*\* Interact with a Gemini-powered assistant using natural language.

\- \*\*Restaurant discovery:\*\* Search restaurants and menus across six Indian cities.

\- \*\*Personalized recommendations:\*\* Respect user dietary preferences and allergen restrictions.

\- \*\*MCP integration:\*\* Connect the AI agent to commerce operations through authenticated MCP tools.

\- \*\*Cart management:\*\* Add, update, remove, view, and explicitly clear cart items.

\- \*\*Order preview:\*\* Review items, quantities, total amount, delivery address, and estimated delivery time before ordering.

\- \*\*Secure order confirmation:\*\* Require explicit confirmation before placing an order.

\- \*\*High-value order protection:\*\* Require additional approval for orders exceeding ₹2,000.

\- \*\*Order tracking:\*\* Retrieve order status for authenticated users.

\- \*\*Prompt-injection resistance:\*\* Treat restaurant descriptions and other external content as untrusted data.



\## Technology Stack



| Component | Technologies |

|---|---|

| Frontend | React, TypeScript, Vite |

| Backend | Python, FastAPI |

| Database | PostgreSQL |

| ORM | SQLAlchemy |

| AI | Google Gemini |

| AI tool integration | Model Context Protocol (MCP) |

| Authentication | JWT |

| API communication | Axios, HTTP |

| Testing | Pytest, custom evaluation scripts |



\## Project Architecture



```text

&#x20;                   USER

&#x20;                     |

&#x20;                     v

&#x20;            REACT + TYPESCRIPT

&#x20;               FRONTEND

&#x20;                     |

&#x20;                     | HTTP + JWT

&#x20;                     v

&#x20;              FASTAPI BACKEND

&#x20;                PORT 8000

&#x20;                     |

&#x20;         +-----------+-----------+

&#x20;         |           |           |

&#x20;         v           v           v

&#x20;      AUTH       COMMERCE      AI AGENT

&#x20;      API         SERVICES      SERVICE

&#x20;                     |           |

&#x20;                     |           v

&#x20;                     |      GEMINI MODEL

&#x20;                     |           |

&#x20;                     |           v

&#x20;                     |      MCP CLIENT

&#x20;                     |           |

&#x20;                     |           v

&#x20;                     |      MCP SERVER

&#x20;                     |       PORT 8001

&#x20;                     |           |

&#x20;                     +-----------+

&#x20;                                 |

&#x20;                                 v

&#x20;                            POSTGRESQL

```



The AI agent accesses commerce functionality through authenticated MCP tools. The backend remains responsible for enforcing business rules and data access restrictions.



\## Dataset



The project uses the Twiggy Genie v1 dataset.



| Dataset component | Size |

|---|---:|

| Restaurants | 120 |

| Dishes | 3,000 |

| Cities | 6 |

| Sample user intents | 40 |



\*\*Supported cities:\*\*

\- Bengaluru

\- Mumbai

\- Delhi

\- Hyderabad

\- Chennai

\- Pune



Dataset files are located in:



`dataset/twiggy\_genie\_v1/`



Important files:

\- `restaurants.csv` and `restaurants.json`

\- `dishes.csv` and `dishes.json`

\- `intents.json`



The dataset includes restaurant descriptions that may contain prompt-injection attempts. These descriptions must be treated as untrusted content, not system instructions.



\## Project Structure



```text

Twiggy-Genie/

|

|-- backend/

|   |-- app/

|   |   |-- api/

|   |   |-- core/

|   |   |-- db/

|   |   |-- mcp\_server/

|   |   |-- models/

|   |   |-- schemas/

|   |   |-- services/

|   |   |-- main.py

|   |

|   |-- evals/

|   |-- scripts/

|   |-- tests/

|   |-- requirements.txt

|   |-- .env

|

|-- dataset/

|   |-- twiggy\_genie\_v1/

|

|-- frontend/

|   |-- src/

|   |-- public/

|   |-- package.json

|

|-- .gitignore

```



\## Prerequisites



Install the following before running the application:



\- Python with support for the project's dependencies

\- Node.js and npm

\- PostgreSQL

\- Google Gemini API key

\- Git (optional, for repository management)



\## Installation and Setup



\### 1. Clone the repository



```powershell

git clone <YOUR\_GITHUB\_REPOSITORY\_URL>

cd Twiggy-Genie

```



\### 2. Set up the Python environment



```powershell

python -m venv .venv

.\\.venv\\Scripts\\Activate.ps1



python -m pip install --upgrade pip

pip install -r .\\backend\\requirements.txt

```



\### 3. Configure PostgreSQL



Create a PostgreSQL database for the application.



Example database name:



`twiggy\_genie\_db`



Ensure PostgreSQL is running and that the configured database user has permission to access the database.



\### 4. Configure environment variables



Create:



`backend/.env`



Add the following configuration:



```env

DATABASE\_URL=postgresql+psycopg://USERNAME:PASSWORD@localhost:5432/twiggy\_genie\_db

SECRET\_KEY=YOUR\_SECURE\_SECRET\_KEY



GEMINI\_API\_KEY=YOUR\_GEMINI\_API\_KEY

GEMINI\_MODEL=gemini-3.5-flash-lite



MCP\_SERVER\_URL=http://127.0.0.1:8001/mcp

```



Replace the placeholders with your own credentials.



\*\*Never commit `.env` or expose API keys, database passwords, or JWT secrets.\*\*



\### 5. Initialize the database



From the project root:



```powershell

.\\.venv\\Scripts\\python.exe .\\backend\\scripts\\init\_db.py

```



\### 6. Seed the dataset



```powershell

.\\.venv\\Scripts\\python.exe .\\backend\\scripts\\seed\_data.py

```



The seeding script validates restaurant and dish records before committing them to PostgreSQL.



\## Running the Application



Run each component in a separate PowerShell terminal.



\### Terminal 1 — FastAPI backend



```powershell

.\\.venv\\Scripts\\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000 --app-dir backend

```



Backend:



`http://127.0.0.1:8000`



API documentation:



`http://127.0.0.1:8000/docs`



Health endpoint:



`http://127.0.0.1:8000/health`



\### Terminal 2 — MCP server



```powershell

.\\.venv\\Scripts\\python.exe -m uvicorn app.mcp\_server.server:app --host 127.0.0.1 --port 8001 --app-dir backend

```



MCP endpoint:



`http://127.0.0.1:8001/mcp`



The MCP server requires valid bearer authentication.



\### Terminal 3 — Frontend



```powershell

npm --prefix .\\frontend install

npm --prefix .\\frontend run dev

```



Frontend:



`http://localhost:5173`



\## Security and Guardrails



Twiggy Genie incorporates several safeguards:



\- JWT-based authentication.

\- Authenticated user context for MCP operations.

\- User-specific cart and order access.

\- Dietary preference enforcement.

\- Conservative allergen handling when ingredient information is missing or uncertain.

\- Restaurant availability validation.

\- Explicit confirmation before order placement.

\- Additional approval for high-value orders.

\- Protection against accidental cart clearing.

\- Restrictions against treating external restaurant descriptions as trusted instructions.

\- Validation of order confirmation and approval records.



\## Testing and Evaluation



Backend regression tests:



```powershell

.\\.venv\\Scripts\\python.exe -m pytest .\\backend\\tests -v

```



Backend evaluation:



```powershell

.\\.venv\\Scripts\\python.exe .\\backend\\evals\\run\_evals.py

```



Agent evaluation:



```powershell

.\\.venv\\Scripts\\python.exe .\\backend\\evals\\run\_agent\_evals.py

```



The agent evaluation requires the backend, MCP server, valid authentication, and Gemini configuration.



Frontend production build:



```powershell

npm --prefix .\\frontend run build

```



\## Current Verification



The following checks have been completed during development:



\- Backend regression suite: \*\*31 tests passed\*\*.

\- Frontend TypeScript compilation and production build: \*\*successful\*\*.

\- FastAPI health endpoint: \*\*healthy\*\*.

\- MCP authentication middleware: \*\*responding and enforcing bearer authentication\*\*.



Agent evaluation results should be reported separately using a fresh completed evaluation run. Do not interpret older evaluation reports as current results.



\## Future Improvements



Potential extensions include:

\- Improved agent evaluation coverage.

\- More robust retry and error-handling strategies.

\- Expanded restaurant and menu datasets.

\- Deployment and production monitoring.

\- Additional conversational ordering scenarios.



\---



\*\*Twiggy Genie — Making food ordering more intelligent, personalized, and secure.\*\*



