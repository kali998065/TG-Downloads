#!/bin/bash

# 定义颜色
GREEN='\033[0;32m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# 机器人主文件路径
BOT_SCRIPT="bot.py"
LOG_FILE="bot.log"
PID_FILE="bot.pid"

function show_menu {
    clear
    echo -e "${GREEN}=== Telegram 机器人管理脚本 ===${NC}"
    echo "1. 启动机器人 (后台运行)"
    echo "2. 停止机器人"
    echo "3. 重启机器人"
    echo "4. 查看运行日志"
    echo "5. 查看运行状态"
    echo "0. 退出"
    echo -e "=============================="
}

function start_bot {
    if [ -f $PID_FILE ]; then
        if ps -p $(cat $PID_FILE) > /dev/null; then
            echo -e "${RED}机器人正在运行中 (PID: $(cat $PID_FILE))${NC}"
            return
        fi
    fi
    
    echo "正在启动机器人..."
    nohup python3 $BOT_SCRIPT > $LOG_FILE 2>&1 &
    echo $! > $PID_FILE
    echo -e "${GREEN}机器人已启动! PID: $(cat $PID_FILE)${NC}"
}

function stop_bot {
    if [ -f $PID_FILE ]; then
        PID=$(cat $PID_FILE)
        if ps -p $PID > /dev/null; then
            echo "正在停止机器人 (PID: $PID)..."
            kill $PID
            rm $PID_FILE
            echo -e "${GREEN}机器人已停止。${NC}"
        else
            echo -e "${RED}PID 文件存在但进程未运行。清理 PID 文件。${NC}"
            rm $PID_FILE
        fi
    else
        echo -e "${RED}机器人未运行。${NC}"
    fi
}

function view_log {
    echo "正在打开日志 (按 Ctrl+C 退出)..."
    tail -f $LOG_FILE
}

function check_status {
    if [ -f $PID_FILE ]; then
        PID=$(cat $PID_FILE)
        if ps -p $PID > /dev/null; then
            echo -e "${GREEN}状态: 运行中 (PID: $PID)${NC}"
        else
            echo -e "${RED}状态: 异常 (PID 文件存在但进程丢失)${NC}"
        fi
    else
        echo -e "${RED}状态: 未运行${NC}"
    fi
}

# 主循环
while true; do
    show_menu
    read -p "请输入选项: " choice
    case $choice in
        1) start_bot ;;
        2) stop_bot ;;
        3) stop_bot; sleep 1; start_bot ;;
        4) view_log ;;
        5) check_status ;;
        0) exit 0 ;;
        *) echo -e "${RED}无效选项${NC}" ;;
    esac
    read -p "按回车键继续..."
done
