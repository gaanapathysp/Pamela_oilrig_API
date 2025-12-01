#!/bin/bash

# =======================================================
# CredainRWA API Control Script (credainnet.sh)
#
# A simple utility to manage the Stage One FastAPI server.
#
# USAGE:
#   chmod +x credainnet.sh
#
#   ./credainnet.sh setup
#   ./credainnet.sh start
#   ./credainnet.sh stop
#   ./credainnet.sh status
#   ./credainnet.sh logs
#   ./credainnet.sh reset
#   ./credainnet.sh test
# =======================================================

# --- Configuration ---
LOG_FILE="logs/credainrwa_api.log"
PID_FILE="credainrwa_api.pid"
APP_MODULE="main:app"
HOST="0.0.0.0"
PORT="8000"
CONDA_ENV_NAME="kosha"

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
check_env() {
    if [ -z "$CONDA_DEFAULT_ENV" ] && [ -z "$VIRTUAL_ENV" ]; then
        echo -e "${YELLOW}Warning: Not running in a Python virtual environment or conda environment.${NC}"
        echo "This script manages the environment automatically via 'conda run',"
        echo "but for development, you may want to activate it:"
        echo "${GREEN}conda activate $CONDA_ENV_NAME${NC}"
    elif [ "$CONDA_DEFAULT_ENV" != "$CONDA_ENV_NAME" ] && [ -n "$CONDA_DEFAULT_ENV" ]; then
        echo -e "${YELLOW}Warning: You are in conda env '$CONDA_DEFAULT_ENV', not '$CONDA_ENV_NAME'.${NC}"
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
    # Check if something is listening on the port
    if lsof -iTCP:$PORT -sTCP:LISTEN &> /dev/null; then
        return 0 # Running
    else
        return 1 # Not running
    fi
}

# --- Main Commands ---

setup() {
    echo "Checking prerequisites..."
    check_command "python3"
    check_command "conda"
    
    echo "Checking for conda environment '$CONDA_ENV_NAME'..."
    if ! conda env list | grep -q "^$CONDA_ENV_NAME "; then
        echo "Creating conda environment '$CONDA_ENV_NAME'..."
        conda create -n $CONDA_ENV_NAME python=3.9 -y
        if [ $? -ne 0 ]; then
            echo -e "${RED}Failed to create conda environment.${NC}"
            exit 1
        fi
    else
        echo "Conda environment '$CONDA_ENV_NAME' already exists."
    fi
    
    echo "Creating requirements.txt..."
cat << EOF > requirements.txt
fastapi
uvicorn[standard]
pydantic
python-dotenv
EOF

    echo "Creating data directory..."
    mkdir -p data

    echo "Creating logs directory..."
    mkdir -p logs

    echo "Installing required Python packages in conda env '$CONDA_ENV_NAME'..."
    conda run -n $CONDA_ENV_NAME pip install -r requirements.txt
    
    if [ $? -eq 0 ]; then
        echo -e "${GREEN}Setup complete.${NC}"
        echo "To activate the environment: ${GREEN}conda activate $CONDA_ENV_NAME${NC}"
        echo "Then run: ${GREEN}./credainnet.sh start${NC}"
    else
        echo -e "${RED}Setup failed. Please check output for errors.${NC}"
    fi
}

start() {
    check_command "conda"
    check_command "lsof" # Port check dependency
    check_env

    if is_running; then
        echo -e "${YELLOW}Server is already running (PID: $(get_pid)).${NC}"
        return
    fi

    # Port conflict check
    if lsof -i :$PORT &> /dev/null; then
        echo -e "${RED}Error: Port $PORT is already in use.${NC}"
        echo "Please stop the other service or change the PORT in $0."
        return 1
    fi

    echo "Starting API server in '$CONDA_ENV_NAME' env..."
    # Start uvicorn in the background using conda env
    conda run --no-capture-output -n $CONDA_ENV_NAME uvicorn $APP_MODULE --host $HOST --port $PORT --forwarded-allow-ips '*' &> $LOG_FILE &
    
    sleep 2 # Give it time to start
    
    # Get the actual Python process PID (not conda wrapper)
    local python_pid=$(lsof -iTCP:$PORT -sTCP:LISTEN -t 2>/dev/null)
    
    if [ -n "$python_pid" ]; then
        echo $python_pid > $PID_FILE
        echo -e "${GREEN}Server started successfully (PID: $python_pid).${NC}"
        echo "Logs available at: $LOG_FILE"
    else
        echo -e "${RED}Server failed to start.${NC}"
        echo "Check $LOG_FILE for details."
        rm -f $PID_FILE
    fi
}

stop() {
    if ! is_running; then
        echo -e "${YELLOW}Server is not running.${NC}"
        rm -f $PID_FILE # Clean up stale PID file
        return
    fi

    # Get PID from port (more reliable)
    local pid=$(lsof -iTCP:$PORT -sTCP:LISTEN -t 2>/dev/null)
    
    if [ -z "$pid" ]; then
        echo -e "${YELLOW}Could not find process on port $PORT.${NC}"
        rm -f $PID_FILE
        return
    fi

    echo "Stopping API server (PID: $pid)..."
    kill $pid 2>/dev/null
    
    # Wait and verify
    sleep 1
    if ! is_running; then
        echo -e "${GREEN}Server stopped successfully.${NC}"
        rm -f $PID_FILE
    else
        echo -e "${YELLOW}Trying force kill...${NC}"
        kill -9 $pid 2>/dev/null
        sleep 1
        if ! is_running; then
            echo -e "${GREEN}Server force-killed.${NC}"
            rm -f $PID_FILE
        else
            echo -e "${RED}Failed to kill process. Please check manually.${NC}"
        fi
    fi
}

status() {
    if is_running; then
        local pid=$(lsof -iTCP:$PORT -sTCP:LISTEN -t 2>/dev/null)
        echo -e "${GREEN}Server is RUNNING (PID: $pid).${NC}"
        echo "API available at: http://localhost:$PORT"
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
    
    echo "Clearing mock database..."
    echo "{\"companies\": {}, \"assets\": {}}" > data/db.json
    
    echo "Clearing mock ledgers..."
    rm -rf data/ledgers
    mkdir -p data/ledgers

    echo "Restarting server..."
    start
}

test() {
    echo "Running CredainRWA test suite..."
    
    # Check if test directory exists
    if [ ! -d "tests" ]; then
        echo -e "${RED}Error: tests/ directory not found.${NC}"
        echo "Please ensure the test files are in place."
        exit 1
    fi
    
    # Install test dependencies if needed
    echo "Installing test dependencies..."
    conda run -n $CONDA_ENV_NAME pip install -r tests/requirements.txt
    
    if [ $? -ne 0 ]; then
        echo -e "${RED}Failed to install test dependencies.${NC}"
        exit 1
    fi
    
    # Install Playwright browsers if needed
    echo "Installing Playwright browsers..."
    conda run -n $CONDA_ENV_NAME playwright install chromium
    
    if [ $? -ne 0 ]; then
        echo -e "${YELLOW}Warning: Playwright browser installation failed.${NC}"
        echo "Frontend tests may not work properly."
    fi
    
    # Start server in background for frontend tests
    echo "Starting server for frontend tests..."
    conda run -n $CONDA_ENV_NAME uvicorn $APP_MODULE --host $HOST --port $PORT --forwarded-allow-ips '*' &> /dev/null &
    SERVER_PID=$!
    
    # Wait for server to start
    sleep 3
    
    # Check if server started
    if ! curl -s http://$HOST:$PORT/docs > /dev/null; then
        echo -e "${RED}Failed to start server for testing.${NC}"
        kill $SERVER_PID 2>/dev/null
        exit 1
    fi
    
    echo "Running tests..."
    conda run -n $CONDA_ENV_NAME python tests/run_tests.py "$@"
    
    TEST_EXIT_CODE=$?
    
    # Stop the test server
    echo "Stopping test server..."
    kill $SERVER_PID 2>/dev/null
    wait $SERVER_PID 2>/dev/null
    
    if [ $TEST_EXIT_CODE -eq 0 ]; then
        echo -e "${GREEN}All tests passed!${NC}"
    else
        echo -e "${RED}Some tests failed.${NC}"
        exit $TEST_EXIT_CODE
    fi
}

# --- Interactive Menu ---
show_menu() {
    clear
    echo -e "${GREEN}╔═══════════════════════════════════════════════════════════╗${NC}"
    echo -e "${GREEN}║         CredainRWA - Stage 1.5 Control Panel              ║${NC}"
    echo -e "${GREEN}╚═══════════════════════════════════════════════════════════╝${NC}"
    echo ""
    
    # Show current status
    if is_running; then
        echo -e "  Status: ${GREEN}● RUNNING${NC} (PID: $(get_pid))"
        echo -e "  API:    ${GREEN}http://localhost:$PORT${NC}"
        echo -e "  Docs:   ${GREEN}http://localhost:$PORT/docs${NC}"
    else
        echo -e "  Status: ${RED}○ STOPPED${NC}"
    fi
    echo ""
    echo -e "${YELLOW}─────────────────────────────────────────────────────────────${NC}"
    echo ""
    echo "  What would you like to do?"
    echo ""
    
    if is_running; then
        echo -e "    ${GREEN}1)${NC} Open Dashboard"
        echo -e "    ${GREEN}2)${NC} View Logs"
        echo -e "    ${GREEN}3)${NC} Stop Server"
        echo -e "    ${GREEN}4)${NC} Reset & Restart (clear all data)"
        echo -e "    ${GREEN}5)${NC} Run Tests"
    else
        echo -e "    ${GREEN}1)${NC} Start Application"
        echo -e "    ${GREEN}2)${NC} Run Tests"
        echo -e "    ${GREEN}3)${NC} Setup Environment"
    fi
    echo ""
    echo -e "    ${RED}0)${NC} Exit"
    echo ""
    echo -e "${YELLOW}─────────────────────────────────────────────────────────────${NC}"
}

open_dashboard() {
    echo "Opening dashboard in browser..."
    # macOS
    if command -v open &> /dev/null; then
        open "index.html"
    # Linux
    elif command -v xdg-open &> /dev/null; then
        xdg-open "index.html"
    else
        echo -e "${YELLOW}Could not auto-open browser.${NC}"
        echo "Please open index.html manually in your browser."
    fi
}

start_and_open() {
    start
    if is_running; then
        sleep 1
        open_dashboard
        echo ""
        echo -e "${GREEN}✓ Server is running and dashboard is open!${NC}"
        echo -e "  Click ${GREEN}'Start Feed'${NC} in the dashboard to begin."
    fi
}

restart() {
    echo "Restarting server..."
    stop
    sleep 1
    start
}

run_interactive() {
    while true; do
        show_menu
        echo -n "  Enter choice: "
        read -r choice
        echo ""
        
        if is_running; then
            # Menu when server is RUNNING
            case $choice in
                1)
                    open_dashboard
                    ;;
                2)
                    logs
                    ;;
                3)
                    stop
                    ;;
                4)
                    reset
                    ;;
                5)
                    test
                    ;;
                0)
                    echo -e "${GREEN}Goodbye!${NC}"
                    exit 0
                    ;;
                *)
                    echo -e "${RED}Invalid option. Please try again.${NC}"
                    ;;
            esac
        else
            # Menu when server is STOPPED
            case $choice in
                1)
                    start_and_open
                    ;;
                2)
                    test
                    ;;
                3)
                    setup
                    ;;
                0)
                    echo -e "${GREEN}Goodbye!${NC}"
                    exit 0
                    ;;
                *)
                    echo -e "${RED}Invalid option. Please try again.${NC}"
                    ;;
            esac
        fi
        
        echo ""
        echo -n "Press Enter to continue..."
        read -r
    done
}

# --- Command-line Argument Parsing ---
COMMAND=$1

# If no command provided, run interactive menu
if [ -z "$COMMAND" ]; then
    run_interactive
    exit 0
fi

# Otherwise, handle command-line arguments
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
    restart)
        restart
        ;;
    run)
        # Quick command to start and open dashboard
        start_and_open
        ;;
    test)
        shift # Remove 'test' from arguments
        test "$@"
        ;;
    *)
        echo -e "${RED}Unknown command: $COMMAND${NC}"
        echo "Usage: $0 {setup|start|stop|restart|status|logs|reset|run|test}"
        echo "Or run without arguments for interactive menu."
        exit 1
        ;;
esac

exit 0