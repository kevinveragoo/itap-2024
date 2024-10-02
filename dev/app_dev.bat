RMDIR /s /q .\prisma\migrations
RMDIR /s /q .\prisma\sqlite3
RMDIR /s /q .\public\cache
CALL pip install matplotlib scipy openpyxl pandas
CALL npm install
CALL npx prisma format
CALL npx prisma migrate dev --name init
CALL npm run dev