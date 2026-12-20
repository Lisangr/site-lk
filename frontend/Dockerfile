FROM node:20-alpine AS builder
WORKDIR /app
COPY package*.json ./
RUN npm install
COPY . .
RUN npm run build

FROM alpine:latest
WORKDIR /app
COPY --from=builder /app/dist /tmp/dist
CMD ["sh", "-c", "rm -rf /app/dist/* && cp -r /tmp/dist/* /app/dist/"]
