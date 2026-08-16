[transport-udp]
type=transport
protocol=udp
bind=0.0.0.0:5060

; ─── Endpoint do cliente SIP ──────────────────────────────────
[${SIP_USERNAME}]
type=endpoint
transport=transport-udp
context=internal
disallow=all
allow=ulaw
allow=alaw
allow=opus
auth=${SIP_USERNAME}-auth
aors=${SIP_USERNAME}
dtmf_mode=rfc4733

[${SIP_USERNAME}-auth]
type=auth
auth_type=userpass
username=${SIP_USERNAME}
password=${SIP_PASSWORD}

[${SIP_USERNAME}]
type=aor
max_contacts=1
remove_existing=yes
