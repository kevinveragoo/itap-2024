#
#  Dockerfile
#  ITAP2024
#  Helper project for Clive and Lin Jing to demo at ITAP 2024.
#
#  Modified by Kevin Veragoo on 20/09/24
#

FROM node:lts-slim
RUN apt-get update && apt-get install -y python3 python3-venv python3-pip  matplotlib scipy openpyxl pandas

#set the working directory in container
WORKDIR /itap2024

#copy all the current build directory files to the working directory of container
COPY . .

#install gpat-compute python requirements
# RUN pip3 install -r src/compute/requirements.txt --break-system-packages

#npm clean and install
RUN npm ci

# migrate Prisma
RUN rm -rf prisma/sqlite3
RUN rm -rf prisma/migrations
RUN npx prisma migrate dev --name init
RUN npm run build

#expose port 3000 from your container to local network
EXPOSE 3000

# set environment variables
ENV ITAP2024_VERSION=1.0

#alternative start the project, if there's an issue with npm start
# RUN npm run dev

#start the development server from your container
ENTRYPOINT [ "npm", "start"]