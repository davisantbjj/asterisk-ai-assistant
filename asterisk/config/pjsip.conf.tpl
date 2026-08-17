[transport-udp]
type=transport
protocol=udp
bind=0.0.0.0:5060
local_net=172.16.0.0/12
local_net=192.168.0.0/16
external_media_address=${EXTERNAL_IP}
external_signaling_address=${EXTERNAL_IP}

[transport-tcp]
type=transport
protocol=tcp
bind=0.0.0.0:5060
local_net=172.16.0.0/12
local_net=192.168.0.0/16
external_media_address=${EXTERNAL_IP}
external_signaling_address=${EXTERNAL_IP}

; ─── Endpoint do cliente SIP ──────────────────────────────────
[${SIP_USERNAME}]
type=endpoint
context=internal
disallow=all
allow=ulaw
allow=alaw
allow=opus
auth=${SIP_USERNAME}-auth
aors=${SIP_USERNAME}
dtmf_mode=rfc4733
rewrite_contact=yes
rtp_symmetric=yes
force_rport=yes
direct_media=no

[${SIP_USERNAME}-auth]
type=auth
auth_type=userpass
username=${SIP_USERNAME}
password=${SIP_PASSWORD}

[${SIP_USERNAME}]
type=aor
max_contacts=1
remove_existing=yes
