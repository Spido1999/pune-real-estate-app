FROM node:20-alpine

WORKDIR /app

COPY package.json pnpm-lock.yaml* ./
COPY apps/web ./apps/web
COPY packages ./packages

RUN npm install

WORKDIR /app/apps/web

RUN npm run build

EXPOSE 3000

CMD ["npm", "start"]
