#!/bin/bash
rm -rf prisma/migrations
rm -rf prisma/sqlite3
npm ci
npx prisma format
npx prisma migrate dev --name init
npm run build