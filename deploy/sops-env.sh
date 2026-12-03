#!/usr/bin/env bash

decrypt_environment() {
  local env_dir="$1"
  local encrypted_file="${env_dir}/.env.enc"

  chmod 600 "$encrypted_file"

  if ! command -v sops >/dev/null 2>&1; then
    echo "SOPS is required to decrypt ${encrypted_file}." >&2
    return 1
  fi

  DECRYPTED_ENV_FILE="$(mktemp "${env_dir}/.env.decrypted.XXXXXX")"
  chmod 600 "$DECRYPTED_ENV_FILE"
  if ! sops decrypt --input-type dotenv --output-type dotenv "$encrypted_file" \
    > "$DECRYPTED_ENV_FILE"; then
    rm -f -- "$DECRYPTED_ENV_FILE"
    unset DECRYPTED_ENV_FILE
    echo "Unable to decrypt ${encrypted_file}." >&2
    return 1
  fi
}

cleanup_decrypted_environment() {
  if [[ -n "${DECRYPTED_ENV_FILE:-}" ]]; then
    rm -f -- "$DECRYPTED_ENV_FILE"
    unset DECRYPTED_ENV_FILE
  fi
}
