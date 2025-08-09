web: gunicorn banking.wsgi --log-file -
#or works good with external database
web: python manage.py migrate && gunicorn banking.wsgi