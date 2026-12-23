#!/usr/bin/env bash
# Claude Code status line that also emails once when a plan window is almost used up.
#
# Claude Code runs this with session JSON on stdin (https://code.claude.com/docs/en/statusline.md).
# It prints e.g. "5h 23% · 7d 41%". When a window reaches 95% it sends one email per window per reset.
#
# Mail settings come from ~/.config/robosensei/alert.env (mode 600), which the user creates from
# tools/quota_alert.env.example. Without that file nothing is sent. Nothing secret is logged.
set -u

THRESHOLD=95
RETRY_SECONDS=300
CONFIG="$HOME/.config/robosensei/alert.env"
CACHE="$HOME/.cache/robosensei"
SELF="$(realpath "${BASH_SOURCE[0]}")"

# Reads KEY=VALUE literally, so a password may hold $, quotes or spaces.
setting() { sed -n "s/^$1=//p" "$CONFIG" | tail -n 1; }

config_problem() {
    [ -f "$CONFIG" ] || { echo "alert off: no alert.env"; return; }
    [ "$(stat -c %a "$CONFIG")" = 600 ] || { echo "alert off: alert.env is not mode 600"; return; }
    local key
    for key in ALERT_TO SMTP_URL SMTP_FROM SMTP_PASSWORD; do
        [ -n "$(setting "$key")" ] || { echo "alert off: $key is empty"; return; }
    done
}

# Resets of one window are hours apart; rounding to 5 minutes keeps a jittering timestamp on one stamp.
stamp_path() { echo "$CACHE/sent_$1_$((($2 + 150) / 300 * 300))"; }

curl_quote() { local s=${1//\\/\\\\}; printf '"%s"' "${s//\"/\\\"}"; }

# Runs detached: Claude Code cancels a status line command that is still running at the next update.
send_alert() {
    local window=$1 used=$2 resets_at=$3 label stamp from to user
    stamp="$(stamp_path "$window" "$resets_at")"
    exec 9>"$CACHE/send_$window.lock"
    flock -n 9 || return 0
    [ ! -e "$stamp" ] || return 0

    case $window in five_hour) label="5-hour" ;; *) label="weekly" ;; esac
    from="$(setting SMTP_FROM)" to="$(setting ALERT_TO)" user="$(setting SMTP_USER)"
    if printf '%s\r\n' \
        "From: $from" "To: $to" "Date: $(LC_ALL=C date -R)" \
        "Subject: Claude usage alert: $label window at $used%" \
        "Content-Type: text/plain; charset=utf-8" "" \
        "The $label window of your Claude plan is at $used% used." \
        "It resets at $(LC_ALL=C date -d "@$resets_at" '+%a %d %b %Y %H:%M %Z')." |
        curl --silent --show-error --max-time 60 --proto '=smtp,smtps' --ssl-reqd --upload-file - \
            --config <(
                printf 'url = %s\n' "$(curl_quote "$(setting SMTP_URL)")"
                printf 'user = %s\n' "$(curl_quote "${user:-$from}:$(setting SMTP_PASSWORD)")"
                printf 'mail-from = %s\n' "$(curl_quote "$from")"
                printf 'mail-rcpt = %s\n' "$(curl_quote "$to")"
            ) 2>/dev/null; then
        touch "$stamp"
        rm -f "$CACHE/send_failed"
    else
        local code=${PIPESTATUS[1]}
        echo "$(date -Is) $window: curl exit $code" >"$CACHE/send_failed"
    fi
}

mkdir -p "$CACHE"
if [ "${1:-}" = --send ]; then
    send_alert "$2" "$3" "$4"
    exit
fi

input="$(cat)"
problem="$(config_problem)"
line=""
while read -r window label used resets_at over; do
    [ -n "$window" ] || continue
    line+="${line:+ · }$label $used%"
    [ "$over" = true ] && [ -z "$problem" ] && [ ! -e "$(stamp_path "$window" "$resets_at")" ] || continue
    # After a failure, wait before trying again.
    [ -z "$(find "$CACHE/send_failed" -newermt "-$RETRY_SECONDS seconds" 2>/dev/null)" ] || continue
    setsid -f "$SELF" --send "$window" "$used" "$resets_at" </dev/null >/dev/null 2>&1
done < <(jq -r --argjson t "$THRESHOLD" '
    .rate_limits // {} | (["five_hour", "5h"], ["seven_day", "7d"]) as [$k, $short]
    | .[$k] // empty | select(.used_percentage != null and .resets_at != null)
    | "\($k) \($short) \(.used_percentage | floor) \(.resets_at | floor) \(.used_percentage >= $t)"
' <<<"$input" 2>/dev/null)

# Shows when the status line last ran and what it was given.
jq -c '{seen_at: (now | todate), version, rate_limits}' <<<"$input" >"$CACHE/last_seen.json" 2>/dev/null

[ -e "$CACHE/send_failed" ] && problem="alert email failed, see ~/.cache/robosensei/send_failed"
echo "${line:-no quota data}${problem:+ · $problem}"
