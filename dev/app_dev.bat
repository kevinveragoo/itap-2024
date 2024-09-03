RMDIR /s /q .\prisma\migrations
RMDIR /s /q .\prisma\sqlite3
RMDIR /s /q .\public\cache
CALL npm install
CALL npx prisma format
CALL npx prisma migrate dev --name init
CALL pip install matplotlib scipy openpyxl
CALL npm run dev