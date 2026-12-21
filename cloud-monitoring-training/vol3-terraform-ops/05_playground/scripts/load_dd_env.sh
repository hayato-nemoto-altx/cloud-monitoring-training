#!/usr/bin/env bash
# 使い方: vol3-terraform-ops フォルダ直下で `source 05_playground/scripts/load_dd_env.sh` を実行してください

ENV_FILE="${1:-.env}"

if [ ! -f "$ENV_FILE" ]; then
  echo "❌ エラー: $ENV_FILE が見つかりません。"
  echo "   cp 05_playground/.env.example .env を実行してキーを設定してください。"
  return 1 2>/dev/null || exit 1
fi

while IFS='=' read -r key val; do
  key="$(echo "$key" | tr -d '[:space:]')"
  [[ -z "$key" || "$key" == \#* ]] && continue
  val="$(echo "$val" | sed -e 's/^[[:space:]]*//' -e 's/[[:space:]]*$//' -e 's/^"//' -e 's/"$//' -e "s/^'//" -e "s/'$//")"
  export "$key=$val"
done < "$ENV_FILE"

SITE_CLEAN="$(echo "${DD_SITE:-ap1.datadoghq.com}" | sed -E 's|^https?://||' | cut -d'/' -f1)"
if [ "$SITE_CLEAN" = "app.datadoghq.com" ]; then
  SITE_CLEAN="datadoghq.com"
elif [ "$SITE_CLEAN" = "app.datadoghq.eu" ]; then
  SITE_CLEAN="datadoghq.eu"
fi

export DD_SITE="$SITE_CLEAN"
export DD_HOST="https://api.${SITE_CLEAN}"

echo "✅ DD_API_KEY / DD_APP_KEY / DD_HOST の環境変数セット完了 (DD_HOST=${DD_HOST})"
