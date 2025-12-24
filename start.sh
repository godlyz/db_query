#!/bin/bash

# Database Query Tool Development Startup Script
# This script starts both backend and frontend development servers concurrently

set -e  # Exit on any error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
PURPLE='\033[0;35m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

# Project root directory
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_DIR="$PROJECT_ROOT/backend"
FRONTEND_DIR="$PROJECT_ROOT/frontend"

# Log files
BACKEND_LOG="$PROJECT_ROOT/backend.log"
FRONTEND_LOG="$PROJECT_ROOT/frontend.log"

# Function to print colored output
print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

print_header() {
    echo -e "${PURPLE}========================================${NC}"
    echo -e "${PURPLE}  Database Query Tool Development Server${NC}"
    echo -e "${PURPLE}========================================${NC}"
    echo
}

# Function to check if a command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Function to check if a port is in use
port_in_use() {
    lsof -i :"$1" >/dev/null 2>&1
}

# Function to wait for a service to be ready
wait_for_service() {
    local url="$1"
    local max_attempts=30
    local attempt=1

    print_status "Waiting for $url to be ready..."

    while [ $attempt -le $max_attempts ]; do
        if curl -s "$url" >/dev/null 2>&1; then
            print_success "$url is ready!"
            return 0
        fi

        echo -n "."
        sleep 1
        attempt=$((attempt + 1))
    done

    echo
    print_error "$url is not ready after $max_attempts attempts"
    return 1
}

# Function to cleanup background processes
cleanup() {
    print_status "Shutting down development servers..."

    # Kill background processes
    if [ ! -z "$BACKEND_PID" ]; then
        kill $BACKEND_PID 2>/dev/null || true
        print_success "Backend server stopped"
    fi

    if [ ! -z "$FRONTEND_PID" ]; then
        kill $FRONTEND_PID 2>/dev/null || true
        print_success "Frontend server stopped"
    fi

    # Clean up log files
    rm -f "$BACKEND_LOG" "$FRONTEND_LOG"

    print_success "All servers stopped"
    exit 0
}

# Set up signal handlers for graceful shutdown
trap cleanup SIGINT SIGTERM

# Main execution starts here
print_header

# Check dependencies
print_status "Checking dependencies..."

# Check Python and uv
if ! command_exists python3; then
    print_error "Python 3 is required but not installed"
    exit 1
fi

if ! command_exists uv; then
    print_error "uv is required but not installed"
    print_status "Install uv with: curl -LsSf https://astral.sh/uv/install.sh | sh"
    exit 1
fi

# Check Node.js
if ! command_exists node; then
    print_error "Node.js is required but not installed"
    exit 1
fi

# Check pnpm (preferred) or fallback to npm/yarn
if command_exists pnpm; then
    NODE_CMD="pnpm"
    print_status "Using pnpm as Node.js package manager"
elif command_exists yarn; then
    NODE_CMD="yarn"
    print_warning "Using yarn (pnpm recommended)"
elif command_exists npm; then
    NODE_CMD="npm"
    print_warning "Using npm (pnpm recommended)"
else
    print_error "No Node.js package manager found (npm, yarn, or pnpm)"
    exit 1
fi

print_success "Dependencies check completed"

# Check if required files exist
if [ ! -f "$BACKEND_DIR/pyproject.toml" ]; then
    print_error "Backend pyproject.toml not found at $BACKEND_DIR/pyproject.toml"
    exit 1
fi

if [ ! -f "$FRONTEND_DIR/package.json" ]; then
    print_error "Frontend package.json not found at $FRONTEND_DIR/package.json"
    exit 1
fi

# Check for environment files
if [ ! -f "$BACKEND_DIR/.env" ]; then
    if [ -f "$BACKEND_DIR/.env.example" ]; then
        print_warning "Backend .env file not found, creating from .env.example"
        cp "$BACKEND_DIR/.env.example" "$BACKEND_DIR/.env"
        print_status "Please edit $BACKEND_DIR/.env to add your OPENAI_API_KEY"
    else
        print_warning "Backend .env file not found"
        print_status "Create $BACKEND_DIR/.env with your configuration"
    fi
fi

if [ ! -f "$FRONTEND_DIR/.env.local" ]; then
    if [ -f "$FRONTEND_DIR/.env.local.example" ]; then
        print_warning "Frontend .env.local file not found, creating from .env.local.example"
        cp "$FRONTEND_DIR/.env.local.example" "$FRONTEND_DIR/.env.local"
    else
        print_warning "Frontend .env.local file not found"
        print_status "Create $FRONTEND_DIR/.env.local with VITE_API_BASE_URL=http://localhost:8000"
    fi
fi

# Install dependencies
print_status "Installing/updating dependencies..."

# Backend dependencies
print_status "Installing backend dependencies..."
cd "$BACKEND_DIR"
if ! uv sync; then
    print_error "Failed to install backend dependencies"
    exit 1
fi

# Frontend dependencies
print_status "Installing frontend dependencies..."
cd "$FRONTEND_DIR"
if ! $NODE_CMD install; then
    print_error "Failed to install frontend dependencies"
    exit 1
fi

# Database migrations
print_status "Running database migrations..."
cd "$BACKEND_DIR"
if ! uv run alembic upgrade head; then
    print_error "Failed to run database migrations"
    exit 1
fi

print_success "Dependencies installation completed"

# Check for port conflicts
BACKEND_PORT=8000
FRONTEND_PORT=5173

if port_in_use $BACKEND_PORT; then
    print_error "Port $BACKEND_PORT is already in use (backend)"
    print_status "Please stop the service using port $BACKEND_PORT or change the port"
    exit 1
fi

if port_in_use $FRONTEND_PORT; then
    print_error "Port $FRONTEND_PORT is already in use (frontend)"
    print_status "Please stop the service using port $FRONTEND_PORT or change the port"
    exit 1
fi

# Start backend server
print_status "Starting backend server..."
cd "$BACKEND_DIR"

# Start backend in background
nohup uv run uvicorn app.main:app --reload --host 0.0.0.0 --port $BACKEND_PORT > "$BACKEND_LOG" 2>&1 &
BACKEND_PID=$!

# Wait a moment for backend to start
sleep 2

# Check if backend started successfully
if ! kill -0 $BACKEND_PID 2>/dev/null; then
    print_error "Backend server failed to start"
    print_error "Check log file: $BACKEND_LOG"
    tail -n 10 "$BACKEND_LOG"
    cleanup
    exit 1
fi

# Wait for backend to be ready
if ! wait_for_service "http://localhost:$BACKEND_PORT/health"; then
    print_error "Backend health check failed"
    print_error "Check log file: $BACKEND_LOG"
    tail -n 10 "$BACKEND_LOG"
    cleanup
    exit 1
fi

print_success "Backend server started (PID: $BACKEND_PID)"
print_status "Backend API: http://localhost:$BACKEND_PORT"
print_status "API Documentation: http://localhost:$BACKEND_PORT/docs"

# Start frontend server
print_status "Starting frontend server..."
cd "$FRONTEND_DIR"

# Start frontend in background
nohup $NODE_CMD dev > "$FRONTEND_LOG" 2>&1 &
FRONTEND_PID=$!

# Wait a moment for frontend to start
sleep 3

# Check if frontend started successfully
if ! kill -0 $FRONTEND_PID 2>/dev/null; then
    print_error "Frontend server failed to start"
    print_error "Check log file: $FRONTEND_LOG"
    tail -n 10 "$FRONTEND_LOG"
    cleanup
    exit 1
fi

# Wait for frontend to be ready (wait for it to start serving)
sleep 2
if kill -0 $FRONTEND_PID 2>/dev/null; then
    print_success "Frontend server started (PID: $FRONTEND_PID)"
    print_status "Frontend Application: http://localhost:$FRONTEND_PORT"
else
    print_error "Frontend server failed to start properly"
    print_error "Check log file: $FRONTEND_LOG"
    tail -n 10 "$FRONTEND_LOG"
    cleanup
    exit 1
fi

# Display server information
echo
print_success "🚀 Database Query Tool development servers are running!"
echo
echo -e "${CYAN}Services:${NC}"
echo -e "  • Backend API:     ${BLUE}http://localhost:$BACKEND_PORT${NC}"
echo -e "  • Frontend App:   ${BLUE}http://localhost:$FRONTEND_PORT${NC}"
echo -e "  • API Docs:       ${BLUE}http://localhost:$BACKEND_PORT/docs${NC}"
echo
echo -e "${CYAN}Process IDs:${NC}"
echo -e "  • Backend PID:    $BACKEND_PID"
echo -e "  • Frontend PID:   $FRONTEND_PID"
echo
echo -e "${CYAN}Log Files:${NC}"
echo -e "  • Backend:        $BACKEND_LOG"
echo -e "  • Frontend:       $FRONTEND_LOG"
echo
echo -e "${CYAN}Commands:${NC}"
echo -e "  • View logs:      ${YELLOW}tail -f $BACKEND_LOG${NC} or ${YELLOW}tail -f $FRONTEND_LOG${NC}"
echo -e "  • Stop servers:   ${YELLOW}Ctrl+C${NC} or ${YELLOW}kill $BACKEND_PID $FRONTEND_PID${NC}"
echo -e "  • Health check:  ${YELLOW}curl http://localhost:$BACKEND_PORT/health${NC}"
echo

# Show log tails briefly
print_status "Recent backend output:"
tail -n 5 "$BACKEND_LOG" 2>/dev/null || echo "No backend output yet"

echo
print_status "Recent frontend output:"
tail -n 5 "$FRONTEND_LOG" 2>/dev/null || echo "No frontend output yet"

echo
print_status "Servers are running. Press Ctrl+C to stop all servers."

# Monitor processes and keep script alive
while true; do
    if ! kill -0 $BACKEND_PID 2>/dev/null; then
        print_error "Backend server has stopped unexpectedly"
        cleanup
        exit 1
    fi

    if ! kill -0 $FRONTEND_PID 2>/dev/null; then
        print_error "Frontend server has stopped unexpectedly"
        cleanup
        exit 1
    fi

    sleep 5
done