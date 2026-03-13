# Super Bot Checklist

Статусная дорожная карта от пустого каркаса до рабочего AI Enthusiast Agent.

## Phase 0. Foundation

- [x] Создать базовую структуру репозитория
- [x] Поднять FastAPI backend
- [x] Поднять Next.js frontend
- [x] Добавить PostgreSQL, Redis, Docker Compose
- [x] Добавить базовые модели БД
- [x] Добавить LangGraph workflow
- [x] Добавить Telegram/OpenAI сервисы

## Phase 1. Multi-Agent Core

- [x] Выделить агентные модули: hunter, scanner, executor, influencer, improver
- [x] Добавить единый registry агентов и их возможностей
- [x] Добавить supervisor, управляющий циклом и состояниями
- [x] Добавить автономный loop с интервалом запуска
- [x] Добавить health/state snapshot для всех агентов

## Phase 2. A2A Node

- [x] Описать node manifest для других агентов
- [x] Добавить machine-readable signal schema
- [ ] Добавить endpoint публикации и получения сигналов
- [x] Добавить capability discovery API
- [ ] Добавить event log для A2A сообщений

## Phase 3. Real Opportunity Ingestion

- [ ] Подключить реальные адаптеры источников
- [ ] Reddit adapter
- [ ] GitHub trends / repositories adapter
- [ ] Product Hunt adapter
- [ ] YouTube trend adapter
- [ ] Freelance / microtask adapter layer
- [ ] Нормализация opportunity objects
- [ ] Антидублирование opportunity

## Phase 4. Execution Engine

- [ ] Добавить очередь задач через Redis
- [ ] Добавить worker для исполнения задач
- [ ] Добавить Playwright actions для простых browser-задач
- [ ] Добавить строгий execution log
- [ ] Добавить retry/failure strategy

## Phase 5. Decision Intelligence

- [ ] Улучшить prompt/evaluation pipeline
- [ ] Добавить scoring policy
- [ ] Добавить ROI strategy engine
- [ ] Добавить adaptive prioritization
- [ ] Добавить memory/history-based decisions

## Phase 6. Telegram Influence Layer

- [x] Базовая публикация в Telegram
- [ ] Добавить шаблоны постов по типам сигналов
- [ ] Добавить постинг daily/weekly reports
- [ ] Добавить лог успешных и неуспешных публикаций
- [ ] Добавить auto-formatting для A2A feed

## Phase 7. Web Platform

- [x] Базовый responsive dashboard
- [x] Добавить manual agent controls
- [ ] Добавить real-time refresh / polling
- [ ] Добавить страницу конфигурации
- [ ] Добавить фильтры, поиск и drill-down views
- [ ] Добавить mobile UX polish

## Phase 8. Production Readiness

- [ ] Добавить миграции Alembic
- [ ] Добавить тесты backend
- [ ] Добавить тесты frontend
- [ ] Добавить structured logging
- [ ] Добавить secrets strategy
- [ ] Добавить deploy profile для VPS
- [ ] Добавить мониторинг и alerts

## Current Focus

1. Подключить реальные источники opportunities
2. Вынести исполнение задач в Redis worker
3. Добавить A2A signal inbox/outbox
4. Проверить локальный запуск
5. Добавить тесты и миграции
