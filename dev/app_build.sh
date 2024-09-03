#!/bin/bash
rm -rf prisma/migrations
rm -rf prisma/sqlite3
rm -rf public/cache
npm install
npx prisma format
npx prisma migrate dev --name init
npm run build
npm ci --omit=dev