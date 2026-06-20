# Testing TaskFlow — Manual Workflow Verification

Run through this checklist after `flask run` to confirm every layer works: web UI, session auth, database relationships, and the JWT REST API.

## 1. Boot check

```bash
flask init-db
flask seed-db
flask run
```
Expected output: `Sample data seeded!` with two test logins printed, then the dev server starting on `http://127.0.0.1:5000`.

## 2. Web UI workflow (manual, in browser)

| Step | Action | Expected result |
|---|---|---|
| 1 | Visit `http://127.0.0.1:5000` | Redirects to `/login` |
| 2 | Log in with `admin@taskflow.com` / `admin123` | Redirects to `/dashboard`, shows stat cards and seeded "Portfolio Development" project |
| 3 | Click **+ New Project** | Form loads; submit a name → redirects to project detail page |
| 4 | Click **+ Add Task** inside a project | Form loads with priority/assignee/deadline fields |
| 5 | Submit a task | Redirects back to project, task appears in table |
| 6 | Change task status dropdown | Page reloads, stat cards and progress bar update immediately |
| 7 | Click **Delete** on a task | Confirms via browser dialog, task disappears |
| 8 | Log out, register a brand-new account | Second user is NOT admin — confirm it can only see its own projects |
| 9 | Log back in as `admin@taskflow.com` | Confirm admin sees ALL projects, including the new user's |

If steps 8–9 behave as described, role-based access control is working correctly.

## 3. REST API workflow (curl or Postman)

```bash
# 1. Get a JWT token
curl -X POST http://127.0.0.1:5000/api/v1/auth/token \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@taskflow.com","password":"admin123"}'
```
Expected: JSON with a `token` field. Copy it — used as `<TOKEN>` below.

```bash
# 2. List projects
curl http://127.0.0.1:5000/api/v1/projects \
  -H "Authorization: Bearer <TOKEN>"
```
Expected: JSON array including "Portfolio Development".

```bash
# 3. Create a project via API
curl -X POST http://127.0.0.1:5000/api/v1/projects \
  -H "Authorization: Bearer <TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{"name":"API Test Project","description":"Created via curl"}'
```
Expected: `201`, returns the new project JSON with an `id`.

```bash
# 4. Create a task under that project (replace <PROJECT_ID>)
curl -X POST http://127.0.0.1:5000/api/v1/projects/<PROJECT_ID>/tasks \
  -H "Authorization: Bearer <TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{"title":"Test task from API","priority":"high"}'
```
Expected: `201`, task JSON returned. **Refresh the dashboard in your browser — the new project and task should now appear there too**, confirming the API and web UI share the same database.

```bash
# 5. Update task status (replace <TASK_ID>)
curl -X PATCH http://127.0.0.1:5000/api/v1/tasks/<TASK_ID> \
  -H "Authorization: Bearer <TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{"status":"done"}'
```
Expected: `200`, `status` field updated in response.

```bash
# 6. Confirm auth is enforced — try without a token
curl http://127.0.0.1:5000/api/v1/projects
```
Expected: `401 {"error": "Token missing"}`

```bash
# 7. Confirm admin-only routes are enforced — log in as the non-admin user from step 8 above, get their token, then:
curl http://127.0.0.1:5000/api/v1/admin/users \
  -H "Authorization: Bearer <NON_ADMIN_TOKEN>"
```
Expected: `403 {"error": "Admin access required"}`

## 4. What this proves (for interviews)

- ✅ Session-based auth (web) and JWT auth (API) both work independently against the same user table
- ✅ Role-based access control enforced at the route level, not just hidden in the UI
- ✅ Database relationships (User → Project → Task) cascade correctly
- ✅ The API and the web UI are two views into the same data — not two separate apps
