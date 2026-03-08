#!/bin/bash
cd /home/ubuntu/projects/amz-price-monitor
/home/ubuntu/projects/amz-price-monitor/.venv/bin/python monitor_all.py >> monitor_all.log 2>&1
