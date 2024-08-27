RMDIR /s /q .\prisma\migrations
RMDIR /s /q .\prisma\sqlite3
CALL npm install
CALL npx prisma format
CALL npx prisma migrate dev --name init
CALL npm run dev