import os
import sys

import mongoengine
import sentry_sdk

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROJECT_DIR = os.path.abspath(os.path.dirname(__file__))
MEILISEARCH_URL = os.getenv("MEILISEARCH_URL", "http://meilisearch:7700")
MEILISEARCH_API_KEY = os.getenv("MEILISEARCH_API_KEY", "")

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = os.environ['DJANGO_SECRET_KEY']
DEBUG = False
LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'Europe/Stockholm'
USE_I18N = True
USE_L10N = True
USE_TZ = True

sentry_dsn = os.getenv('SENTRY_URL') or os.getenv('SENTRY_API')
if sentry_dsn:
    sentry_sdk.init(
        dsn=sentry_dsn,
        send_default_pii=False,
        release='backend-0.0.1',
        traces_sample_rate=0.01,
        profiles_sample_rate=0.01,
    )

# Application definition

HEALTH_CHECKS = {
    'DISABLE': ['health_check.db'],
}
INSTALLED_APPS = [
    'daphne',
    'channels',
    'health_check',
    'health_check.cache',
    #'health_check.storage',
    #'health_check.contrib.migrations',
    'health_check.contrib.rabbitmq',
    'health_check.contrib.redis',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'apps.api',
    'apps.app',
    'apps.tmdb',
    'apps.imdb',
    'apps.trakt',
    'celery',
    'corsheaders',
    'django_crontab',
    'behave_django'
]
# Only to enable healthcheck...
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True
    }
]
CRONJOBS = [
    # TMDB
    ('0 9 * * *', 'apps.tmdb.tmdb_importer.cron_endpoint_for_checking_updateable_movies', '>> /tmp/scheduled_job.log'),
    ('0 10 * * *', 'apps.tmdb.tmdb_importer.base_import', '>> /tmp/scheduled_job.log'),
    ('0 */2 * * *', 'apps.tmdb.tmdb_importer.fetch_tmdb_data_concurrently', '>> /tmp/scheduled_job.log'),
    ('0 0 * * 1', 'apps.tmdb.tmdb_importer.populate_discovery_movies', '>> /tmp/scheduled_job.log'),
    # IMDB
    ('0 1 * * *', 'apps.imdb.imdb_importer.import_imdb_ratings', '>> /tmp/scheduled_job.log'),
    ('0 0 * * 2', 'apps.imdb.imdb_importer.import_imdb_alt_titles', '>> /tmp/scheduled_job.log'),
]
STATIC_URL = '/static/'

MIDDLEWARE = [
    'apps.api.middleware.HealthCheckHostBypassMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
]

# CORS_ALLOW_ALL_ORIGINS = True
ALLOWED_HOSTS = [
    'localhost',
    '127.0.0.1',
    'tmdb',                              # Docker Compose service name
    'tmdb.worldinmovies.svc.cluster.local',  # internal K8s service
    'worldinmovies.labb.site',           # production domain
]
CORS_ALLOWED_ORIGIN_REGEXES = [
    r'^https?://localhost(:\d+)?$',   # dev
    r'^https://worldinmovies\.labb\.site$', # prod
    r'^capacitor://localhost$',       # mobile app
]

environment = os.environ.get('ENVIRONMENT', 'docker')

# RABBITMQ
rabbit_url = os.environ.get('RABBITMQ_URL', 'rabbitmq')
mq_user = os.environ.get('RABBITMQ_DEFAULT_USER', 'seppa')
mq_pass = os.environ['RABBITMQ_DEFAULT_PASS']
CELERY_BROKER_URL = os.environ.get('CELERY_BROKER_URL', f"amqp://{mq_user}:{mq_pass}@{rabbit_url}")
CELERY_TIMEZONE = "Europe/Stockholm"
CELERY_BROKER_CONNECTION_RETRY_ON_STARTUP = True
# Declare pidbox control + event queues as exclusive so RabbitMQ 4.3+ no
# longer needs the deprecated transient_nonexcl_queues permit. These match
# the defaults Celery 5.7/kombu 5.6 will ship with.
CELERY_CONTROL_QUEUE_EXCLUSIVE = True
CELERY_EVENT_QUEUE_EXCLUSIVE = True

ROOT_URLCONF = 'settings.urls'
ASGI_APPLICATION = 'settings.asgi.application'
BROKER_URL = CELERY_BROKER_URL
REDIS_URL = os.environ.get('REDIS_CONNECTION', 'redis://redis')
if 'test' in sys.argv or 'behave' in sys.argv:
    CHANNEL_LAYERS = {
        "default": {
            "BACKEND": "channels.layers.InMemoryChannelLayer"
        }
    }
else:
    CHANNEL_LAYERS = {
        'default': {
            'BACKEND': "channels_redis.core.RedisChannelLayer",
            'CONFIG': {
                'hosts': [REDIS_URL],
                "capacity": 1500,  # default 100
                "expiry": 10
            }
        }
    }

# ---------------- MONGO -----------------
if environment == 'docker' or environment == 'localhost':
        mongo_url = os.environ.get('MONGO_URL', 'mongo')
        mongo_user = os.environ.get('MONGO_USER', 'seppa')
        mongo_pass = os.environ['MONGO_PASSWORD']
        # CI integration tests use test MongoDB with users in 'admin' database
        auth_source = os.environ.get('MONGO_AUTH_SOURCE', 'tmdb')
        mongoengine.connect(
            host=mongo_url,
            port=27017,
            username=mongo_user,
            password=mongo_pass,
            db='tmdb',
            authSource=auth_source,
            serverSelectionTimeoutMS=3000
        )
else:
    mongo_url = os.environ.get('MONGO_URL')
    mongoengine.connect('test', host=f"{mongo_url}")


DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': os.path.join(BASE_DIR, 'db.sqlite3')
    }
}

# Password validation
# https://docs.djangoproject.com/en/1.11/ref/settings/#auth-password-validators

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]
# Internationalization
# https://docs.djangoproject.com/en/1.11/topics/i18n/

LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'standard': {
            'format': '%(asctime)s %(levelname)s [%(name)s:%(lineno)s] %(module)s %(process)d %(thread)d %(message)s'
        }
    },
    'handlers': {
        'gunicorn': {
            'level': 'INFO',
            'class': 'logging.StreamHandler',
            'formatter': 'standard'
        },
        'console': {
            'level': 'INFO',
            'class': 'logging.StreamHandler',
            'formatter': 'standard'
        },
    },
    "root": {
        "handlers": ["console"],
        "level": "INFO",
    },
    'loggers': {
        'gunicorn.error': {
            'handlers': ['console'],
            'level': 'INFO',
            'propagate': True,
        },
        'django': {
            'handlers': ['console'],
            'level': 'INFO',
            'propagate': True,
        },
    }
}
