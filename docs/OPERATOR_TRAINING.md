# NirapodNet Operator Training (Phase 5 — First Real Pilot)

For the people who will run NirapodNet during the pilot:
**operators** (send broadcasts, watch SOS and check-ins),
**admins** (manage accounts and backups), and **everyone
else** (send SOS, check in, read broadcasts). No technical
background is needed. If you can use a phone browser, you
can use this.

## 1. Before the pilot: accounts and roles

There are five roles. What you can do depends on yours:

| Role | Can do |
|------|--------|
| user | Send SOS, check in, read broadcasts, send messages |
| rescue, responder | Everything a user can, plus see all SOS incidents and all check-ins |
| operator | Everything above, plus send broadcasts |
| admin | Everything above, plus change roles, see the audit log, take backups |

- The admin creates the first admin account when the server
  is set up (see `docs/DEPLOYMENT.md`).
- The admin gives people their role on the dashboard
  (User Roles block). **Changing someone's role logs them
  out** — they must log in again with the same password.
- Give the operator role only to people who are actually
  on duty during the pilot.

## 2. Opening the app and logging in

1. Connect to the same Wi-Fi as the pilot server.
2. Open the pilot URL in the browser, e.g.
   `https://192.168.1.19:8000` (the pilot lead gives you the
   real address).
3. The browser will warn "Not secure" because the
   certificate is self-signed. The connection is still
   encrypted — tap "Advanced" → "Proceed" once.
4. Type a username and a password (at least 8 characters)
   and tap Join.
   - **First time:** a new account is created automatically.
   - **Returning:** the same username and password logs
     you back in.
5. Your password is yours alone. Never share it, and log
   out (top-right button) on a shared device.

At the top of the screen you will see the network status
(online/offline) and a "Pending" count. If the network
drops, messages wait in the queue and send when it comes
back — check the count before assuming a message went out.

## 3. What everyone does

### Read a broadcast

When an operator sends a broadcast, a banner appears at the
top of everyone's screen with the priority and the message.
Tap the acknowledge button so the operator knows you saw
it. Do not ignore a Critical broadcast.

### Send an SOS

1. Pick the type: Flood, Medical, Fire, Trapped, or Other.
2. Add a short description if you can (optional, e.g.
   "2 people, ground floor, water rising").
3. Tap **SEND SOS**.

The SOS goes to every operator, responder and rescue user
immediately. Send it once — tapping again creates a second
incident.

### Check in

Tap one of the four buttons:

- **SAFE** — you are safe.
- **NEED_HELP** — you need help (but it is not an SOS).
- **NOT_AT_LOCATION** — you are not at the expected place.
- **UNABLE_TO_RESPOND** — you cannot respond right now.

Check in again whenever your situation changes. Operators
watch the summary to see who still needs help.

### Send a message

Type in the box at the bottom and tap Send. Messages are
for coordination, not for emergencies — use SOS for those.

## 4. What the operator does

Your Operator Dashboard appears after you log in. It has
four blocks.

### Send a broadcast

1. **Type:** a short label, e.g. "Flood Warning".
2. **Priority:** Critical, High, Medium (default), or Low.
   Use **Critical only for real, immediate danger** —
   everyone gets interrupted.
3. **Message:** clear and short. Say what is happening,
   where, and what people should do. Example: "Water
   rising on the ground floor. Move to the first floor
   now. Do not use the lift."
4. Tap **Send Broadcast**. Check the status line under the
   button — it tells you whether it went out.

A broadcast goes to **everyone**. Read it twice before
sending. You cannot unsend it.

### Watch SOS incidents

Tap **Refresh** to see the latest list. Each incident shows
its type, description, who sent it, and its status:

- **OPEN** → someone has just asked for help.
- **RESPONDING** → help is on the way.
- **ON-SCENE** → help has arrived.
- **RESOLVED** → the incident is finished.

Move an incident through the statuses in that order. Do
not mark it RESOLVED until the person is actually safe —
an invalid jump is rejected by the server.

### Check the audit log

The Audit Log block (also on your dashboard) records every
important action: broadcast sent, SOS status changed, role
changed, failed logins. If something looks wrong, check
here first.

### Watch check-ins

Tap **Refresh** under Check-In Summary. You see how many
people checked in as SAFE, NEED_HELP, NOT_AT_LOCATION, or
UNABLE_TO_RESPOND, and the full list underneath. Anyone
showing NEED_HELP or UNABLE_TO_RESPOND after a broadcast
needs a follow-up.

## 5. What only the admin does

- **User Roles:** change a user's role. The user is logged
  out by the change and must log in again.
- **Backup:** take a backup before every drill
  (`GET /api/admin/backup`). See `docs/DEPLOYMENT.md`.

## 6. When things go wrong

| Problem | What to do |
|---|---|
| Page will not load | Check Wi-Fi; check the URL with the pilot lead; the server may be down. |
| "Not secure" warning | Expected (self-signed certificate). Tap Advanced → Proceed. |
| Wrong password / cannot log in | Passwords are case-sensitive. Ask the admin to check the account — do not keep guessing (repeated wrong logins are rate-limited and logged). |
| Broadcast did not arrive | Check the network status at the top. Ask the operator to check the status line under the Send button, and the audit log. |
| SOS status will not change | Statuses must go in order (OPEN → RESPONDING → ON-SCENE → RESOLVED). A jump is rejected. |
| App feels stuck after a role change | Log out and log in again — a role change ends your old session. |

## 7. Practice drill (about 30 minutes)

Run this once before the real pilot day, with the same
people who will be on duty.

1. **Everyone logs in** (5 min). Admin checks that all
   operators show the Operator Dashboard.
2. **Test broadcast** (5 min). Operator sends a Medium
   broadcast ("Drill: this is a test"). Everyone confirms
   they saw the banner and taps acknowledge.
3. **Test SOS** (10 min). One volunteer sends an SOS
   (type Other, description "drill"). Operator watches it
   appear, moves it OPEN → RESPONDING → ON-SCENE →
   RESOLVED, and the volunteer confirms the status
   updates on their screen.
4. **Test check-in** (5 min). Everyone taps SAFE.
   Operator reads the summary and confirms the count
   matches the number of people in the room.
5. **Debrief** (5 min). Admin takes a backup. Everyone
   says what was confusing — that becomes the feedback
   for Phase 5.

## 8. Do / Don't

**Do:** read a broadcast before acting on it; check in
when your situation changes; keep your password private;
tell the admin about anything confusing — that is the
pilot feedback.

**Don't:** send a test broadcast as Critical; send the
same SOS twice; mark an SOS RESOLVED before the person is
safe; share the admin password; use the pilot server for
anything unrelated to the pilot.
