#!/usr/bin/env bash

curl -s -X POST http://127.0.0.1:8000/query \
  -H "Content-Type: application/json" \
  -d '{"user_id":1,"question":"How much did I spend on food last month?"}'

echo

curl -s -X POST http://127.0.0.1:8000/query \
  -H "Content-Type: application/json" \
  -d '{"user_id":1,"question":"Show spending by category this month"}'

echo

curl -s -X POST http://127.0.0.1:8000/query \
  -H "Content-Type: application/json" \
  -d '{"user_id":2,"question":"How much did I spend on food last month?"}'

echo

curl -s -X POST http://127.0.0.1:8000/query \
  -H "Content-Type: application/json" \
  -d '{"user_id":2,"question":"How much did I spend on food last month?"}'
