# WhatsApp Web Clone – FastAPI + React (Socket.IO, MongoDB)

##### A minimal WhatsApp Web-style chat UI with real-time messaging, built for learning full‑stack patterns and best practices.

## Tech stack
#### Frontend: React + TypeScript, Vite, Socket.IO client, Axios, date-fns, react-icons
#### Backend: FastAPI, Motor (MongoDB), Python Socket.IO (ASGI), Pydantic v2 + pydantic-settings
#### Database: MongoDB (Atlas)
#### Infra: Docker/Docker Compose, Render-ready configs, CORS-safe setup


## Project Structure
```
whatsapp-clone/
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── __init__.py
│   ├── main.py
│   ├── config.py
│   ├── db.py
│   ├── insert_data.py
│   ├── requirements.py
│   ├── schemas.py
│   ├── sockets.py
│   └── services/
│       ├── conversation_service.py
│   └── sample_data/
│       ├── conversation_1_message_1.json
│       ├── conversation_1_message_2.json
│       ├── conversation_1_status_1.json
│       ├── conversation_1_status_2.json
│       ├── conversation_2_message_1.json
│       ├── conversation_2_message_2.json
│       ├── conversation_2_status_1.json
│       └── conversation_2_status_2.json
└── frontend_react/
    ├── Dockerfile
    ├── package.json
    └── src/
        └── utils/
            └── date.tsx
        └── api.tsx
        ├── App.tsx
        ├── App.css
        ├── index.tsx
        └── index.css
        └── main.tsx
        └── sockets.tsx
        └── types.tsx
    ├── tsconfig.node.json
    ├── tsconfig.json
    ├── vite.config.ts
```
        
## Local Development with Docker for backend and frontend

### Backend Steps:

#### 1. Clone and Setup
```
git clone https://github.com/Sweekar07/WhatsApp-Clone.git
cd whatsApp-clone
```

#### 2. Build Your Docker Image
```
cd backend
docker build -t whatsapp-backend .
```

#### 3. To start the backend
```
docker run -d --name whatsapp-backend-container -p 8000:8000 -e MONGODB_URL="mongodb+srv://<username>:<password>@freemongodb.klu4k.mongodb.net/?retryWrites=true&w=majority&appName=freeMongoDB" -e FRONTEND_URL="http://localhost:5173" -e PORT=8000 whatsapp-backend
```

#### 4. To visit the endpoint, paste the URL below into the browser
```
http://localhost:8000/
```

##### Using the Docker Desktop application, we can pause/kill our Docker backend container, or use the Docker command.
<img width="1918" height="1078" alt="image" src="https://github.com/user-attachments/assets/d3d199b0-f632-452e-af1c-34d1e3d317a1" />


### Frontend steps:

#### 1. Build Your Docker Image
```
cd frontend_react
docker build -t whatsapp-frontend .
```

#### 2. To start the frontend
```
docker run -d --name whatsapp-frontend-container -p 5173:5173 whatsapp-frontend
```

#### 3. To visit the frontend, paste the URL below in the browser
```
http://localhost:5173/
```

##### Using the Docker Desktop application, we can pause/kill our Docker backend container, or use the Docker command.
<img width="1918" height="1078" alt="image" src="https://github.com/user-attachments/assets/9c8178e2-ff86-4e6e-a92b-3d1b6f77db4c" />


## Key Features Implemented
### ✅ Backend (FastAPI + Python)

#### RESTful API endpoints
#### MongoDB integration
#### WebSocket support for real-time updates (One-way real message forwarded)

### ✅ Frontend (React.js)

#### WhatsApp Web-like UI design
#### Responsive mobile-friendly interface

### API Endpoints
 
#### GET /ping - Health check and mongo db connection
#### GET /conversations - Get all conversations
#### GET /conversations/{chat_id} - Get messages for contact
#### POST /conversations/{chat_id}/send - Send new message
