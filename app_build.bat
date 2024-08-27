RMDIR /s /q .\prisma\migrations
RMDIR /s /q .\prisma\sqlite3
CALL npm install
CALL npm ci
CALL npx prisma format
CALL npx prisma migrate dev --name init
CALL npm run build
CALL npm run start