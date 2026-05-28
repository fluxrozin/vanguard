FROM node:22-alpine AS base

FROM base AS deps
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci

FROM base AS builder
WORKDIR /app
COPY --from=deps /app/node_modules ./node_modules
COPY . .
ENV NEXT_TELEMETRY_DISABLED=1
# Server Action ID をビルド間で安定化（未設定だとデプロイ直後に古いタブから 404 しうる）
ARG NEXT_SERVER_ACTIONS_ENCRYPTION_KEY
ENV NEXT_SERVER_ACTIONS_ENCRYPTION_KEY=${NEXT_SERVER_ACTIONS_ENCRYPTION_KEY}
RUN npm run build

FROM base AS runner
WORKDIR /app
ENV NODE_ENV=production
ENV NEXT_TELEMETRY_DISABLED=1

# Alpine 既定は UTC。tzdata + TZ でコンテナログ（Vector 経由の ./logs/*.log）を JST に揃える
RUN apk add --no-cache tzdata
ENV TZ=Asia/Tokyo

RUN addgroup --system --gid 1001 nodejs
RUN adduser --system --uid 1001 nextjs

COPY --from=builder /app/public ./public
# リポジトリ直下に別 lockfile があると standalone が `.next/standalone/frontend/` に出力されることがある
COPY --from=builder /app/.next/standalone /opt/next-standalone
COPY --from=builder /app/.next/static /opt/next-static
RUN mkdir -p /app/.next/static \
    && if [ -f /opt/next-standalone/server.js ]; then \
         cp -a /opt/next-standalone/. /app/; \
       elif [ -f /opt/next-standalone/frontend/server.js ]; then \
         cp -a /opt/next-standalone/frontend/. /app/; \
       else \
         echo "next standalone: server.js が見つからない" >&2; \
         find /opt/next-standalone -name server.js -print; \
         exit 1; \
       fi \
    && cp -a /opt/next-static/. /app/.next/static/ \
    && chown -R nextjs:nodejs /app

USER nextjs

EXPOSE 3000
ENV PORT=3000
ENV HOSTNAME="0.0.0.0"

CMD ["node", "server.js"]
