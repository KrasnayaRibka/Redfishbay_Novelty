from django.apps import apps
import json


def texts_config(request):
    return {'TEXTS_CONFIG': apps.get_app_config('texts')}


def texts_config_js(request):
    data = apps.get_app_config('texts')
    return {'TEXTS_CONFIG_JS': data.js_settings}


def current_user_js(request):
    c_user = request.user
    user_dict = {
        "is_authenticated": c_user.is_authenticated,
    }
    if c_user.is_authenticated:
        user_dict = {
            "id": c_user.id,
            "username": c_user.username,
            "first_name": c_user.first_name,
            "last_name": c_user.last_name,
            "email": c_user.email,
            "is_staff": c_user.is_staff,
            "is_active": c_user.is_active,
            "is_authenticated": c_user.is_authenticated,
        }
    return {'CURRENT_USER_JS': json.dumps(user_dict)}
