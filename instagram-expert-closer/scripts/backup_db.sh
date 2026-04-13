#!/bin/bash

BACKUP_DIR="/backups"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_FILE="$BACKUP_DIR/expert_closer_$TIMESTAMP.sql"

mkdir -p $BACKUP_DIR

echo "Creating backup: $BACKUP_FILE"

docker-compose exec -T postgres pg_dump -U expert_closer expert_closer > $BACKUP_FILE

if [ $? -eq 0 ]; then
    echo "✅ Backup created successfully"
    
    # Удаляем старые бэкапы (старше 7 дней)
    find $BACKUP_DIR -name "expert_closer_*.sql" -mtime +7 -delete
    echo "🧹 Cleaned old backups"
else
    echo "❌ Backup failed"
    exit 1
fi