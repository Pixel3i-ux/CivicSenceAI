# CivicFix

Civic issue reporting platform built with Django.

[Deploy CivicFix to Vercel](https://vercel.com/new/clone?repository-url=https%3A%2F%2Fgithub.com%2FPixel3i-ux%2FCivicSenceAI)

The Vercel link starts a new deployment setup; it is not a live deployment URL.
Configure the environment variables below and apply the database migrations
locally before using the deployment.

## Configuration

Set these environment variables:

- `DATABASE_URL` for Supabase Postgres
- `DJANGO_SECRET_KEY`
- `ALLOWED_HOSTS`
- `SUPABASE_URL`
- `SUPABASE_SERVICE_ROLE_KEY`

For deployments using provider defaults, `SECRET_KEY` may be used instead of
`DJANGO_SECRET_KEY`, and `POSTGRES_URL` or `SUPABASE_DB_URL` may be used instead
of `DATABASE_URL`. Storage also accepts `NEXT_PUBLIC_SUPABASE_URL` and
`SUPABASE_SECRET_KEY` as aliases.

Uploads are written to the Supabase Storage bucket `reports`; only public URLs are stored in Postgres.

## Local setup

Set the required environment variables before starting Django. The same values
belong in the Vercel project settings for deployment. Do not commit secret values.

```bash
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Staff accounts are provisioned locally through Django admin. Create one
`StaffProfile` per staff account, set its department, and mark the system-wide
administrator as `is_super_admin`. Add crews and vehicles as `Resource` records.
The incident resource assignment field has a new migration; apply migrations to
the Supabase database locally before using resource assignment in a deployment.
