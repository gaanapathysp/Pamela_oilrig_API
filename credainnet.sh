#!/bin/bash

# =======================================================
# M5 API Control Script (credainnet.sh)
#
# A simple utility to manage the Stage One FastAPI server.
#
# USAGE:
#   chmod +x credainnet.sh
#
#   ./credainnet.sh start
#   ./credainnet.sh stop
#   ./credainnet.sh status
#   ./credainnet.sh logs
#   ./credainnet.sh reset
#   ./credainnet.sh setup
# =======================================================

# --- Configuration ---
LOG_FILE="m5_api.log"
PID_FILE="m5_api.pid"
APP_MODULE="main:app"
HOST="0.0.0.0"
PORT="8000"

# --- Colors ---
GREEN="\033[0;32m"
YELLOW="\033[1;33m"
RED="\033[0;31m"
NC="\033[0m" # No Color

# --- Helper Functions ---

# Check if required commands are installed
check_command() {
    if ! command -v $1 &> /dev/null; then
        echo -e "${RED}Error: '$1' command not found.${NC}"
        echo "Please install $1 to continue."
        if [ "$1" == "uvicorn" ] || [ "$1" == "pip" ]; then
            echo "Try running: ${GREEN}./credainnet.sh setup${NC}"
        fi
        exit 1
    fi
}

# Check for Python virtual environment or conda env
check_venv() {
    if [ -z "$CONDA_DEFAULT_ENV" ] && [ -z "$VIRTUAL_ENV" ]; then
        echo -e "${YELLOW}Warning: Not running in a Python virtual environment or conda environment.${NC}"
        echo "It is highly recommended to use a venv or conda env."
        echo "For conda: ${GREEN}conda activate kosha${NC}"
        echo "For venv: ${GREEN}python3 -m venv venv && source venv/bin/activate${NC}"
    fi
}

get_pid() {
    if [ -f "$PID_FILE" ]; then
        cat "$PID_FILE"
    else
        echo ""
    fi
}

is_running() {
    local pid=$(get_pid)
    if [ -n "$pid" ] && ps -p $pid > /dev/null; then
        return 0 # Running
    else
        return 1 # Not running
    fi
}

# --- Main Commands ---

setup() {
    echo "Checking prerequisites..."
    check_command "python3"
    check_command "pip"
    check_command "conda"
    
    echo "Checking for conda environment 'kosha'..."
    if ! conda env list | grep -q "^kosha "; then
        echo "Creating conda environment 'kosha'..."
        conda create -n kosha python=3.9 -y
        if [ $? -ne 0 ]; then
            echo -e "${RED}Failed to create conda environment.${NC}"
            exit 1
        fi
    else
        echo "Conda environment 'kosha' already exists."
    fi
    
    echo "Creating requirements.txt..."
cat << EOF > requirements.txt
fastapi
uvicorn[standard]
pydantic
python-dotenv
EOF

    echo "Installing required Python packages in conda env 'kosha'..."
    conda run -n kosha pip install -r requirements.txt
    
    if [ $? -eq 0 ]; then
        echo -e "${GREEN}Setup complete.${NC}"
        echo "To activate the environment: ${GREEN}conda activate kosha${NC}"
        echo "Then run: ${GREEN}./credainnet.sh start${NC}"
    else
        echo -e "${RED}Setup failed. Please check output for errors.${NC}"
    fi
}

start() {
    check_command "uvicorn"
    check_command "lsof" # Added port check dependency
    check_venv

    if is_running; then
        echo -e "${YELLOW}Server is already running (PID: $(get_pid)).${NC}"
        return
    fi

    # ADDED: Port conflict check
    if lsof -i :$PORT &> /dev/null; then
        echo -e "${RED}Error: Port $PORT is already in use.${NC}"
        echo "Please stop the other service or change the PORT in $0."
        return 1
    fi

    echo "Starting M5 API server..."
    # Start uvicorn in the background using conda env
    # Log stdout/stderr to LOG_FILE
    # Save its PID to PID_FILE
    conda run -n kosha uvicorn $APP_MODULE --host $HOST --port $PORT --forwarded-allow-ips '*' &> $LOG_FILE &
    echo $! > $PID_FILE

    sleep 1 # Give it a second to start

    if is_running; then
        echo -e "${GREEN}Server started successfully (PID: $(get_pid)).${NC}"
        echo "Logs available at: $LOG_FILE"
    else
        echo -e "${RED}Server failed to start.${NC}"
        echo "Check $LOG_FILE for details."
        rm -f $PID_FILE
    fi
}

stop() {
    local pid=$(get_pid)
    if ! is_running; then
        echo -e "${YELLOW}Server is not running.${NC}"
        rm -f $PID_FILE # Clean up stale PID file
        return
    fi

    echo "Stopping M5 API server (PID: $pid)..."
    kill $pid
    
    # Wait and verify
    sleep 1
    if ! is_running; then
        echo -e "${GREEN}Server stopped successfully.${NC}"
        rm -f $PID_FILE
    else
        echo -e "${RED}Failed to stop server. Trying force kill...${NC}"
        kill -9 $pid
        sleep 1
        if ! is_running; then
            echo -e "${GREEN}Server force-killed.${NC}"
            rm -f $PID_FILE
        else
            echo -e "${RED}Failed to kill process $pid. Please check manually.${NC}"
        fi
    fi
}

status() {
    if is_running; then
        echo -e "${GREEN}Server is RUNNING (PID: $(get_pid)).${NC}" # FIX: Corrected typo 'get_timestap' to 'get_pid'
        echo "API should be available at: http://$HOST:$PORT"
    else
        echo -e "${RED}Server is STOPPED.${NC}"
    fi
}

logs() {
    if [ -f "$LOG_FILE" ]; then
        echo "Following logs ($LOG_FILE)... (Press Ctrl+C to stop)"
        tail -f $LOG_FILE
    else
        echo -e "${YELLOW}Log file not found. Is the server running?${NC}"
    fi
}

reset() {
    echo "Resetting server..."
    stop
    echo "Clearing log file..."
    rm -f $LOG_FILE
    echo "Restarting server..."
    start
}

# --- Command-line Argument Parsing ---
COMMAND=$1

if [ -z "$COMMAND" ]; then
    echo "Usage: $0 {setup|start|stop|status|logs|reset}"
    exit 1
fi

case $COMMAND in
    setup)
        setup
        ;;
    start)
        start
        ;;
    stop)
        stop
        ;;
    status)
        status
        ;;
    logs)
        logs
        ;;
    reset)
        reset
        ;;
    *)
        echo -e "${RED}Unknown command: $COMMAND${NC}"
        echo "Usage: $0 {setup|start|stop|status|logs|reset}"
        exit 1
        ;;
esac

exit 0