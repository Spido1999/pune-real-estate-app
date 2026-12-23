# Build stage
FROM node:20-alpine AS builder

WORKDIR /build

# Copy monorepo root and packages
COPY package.json pnpm-lock.yaml* ./
COPY packages ./packages
COPY apps/api ./apps/api

# Install dependencies
RUN npm install

# Build shared package
RUN npm run build --workspace=packages/shared

# Build API
WORKDIR /build/apps/api
RUN npm run build

# Runtime stage
FROM node:20-alpine

WORKDIR /app

COPY --from=builder /build/apps/api/dist ./dist
COPY --from=builder /build/apps/api/package.json ./
COPY --from=builder /build/node_modules ./node_modules

EXPOSE 3001

CMD ["node", "dist/index.js"]
