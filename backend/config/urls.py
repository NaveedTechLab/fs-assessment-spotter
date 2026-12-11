from django.urls import path, re_path
from django.http import JsonResponse, FileResponse
from django.conf import settings
from django.views.decorators.http import require_POST, require_GET
from domain.service import handle_plan

@require_POST
def plan(request):
    result, status = handle_plan(request.body)
    return JsonResponse(result, status=status)

@require_GET
def health(request):
    return JsonResponse({'status': 'ok', 'service': 'spotter', 'framework': 'django'})

@require_GET
def index(request):
    file = settings.BASE_DIR / 'dist' / 'index.html'
    if not file.exists():
        return JsonResponse({'error': 'Build the React frontend with npm run build.'}, status=503)
    return FileResponse(file.open('rb'), content_type='text/html')

@require_GET
def favicon(request):
    return FileResponse((settings.BASE_DIR / 'public' / 'favicon.svg').open('rb'), content_type='image/svg+xml')

urlpatterns = [path('api/plan', plan), path('api/health', health), path('favicon.svg', favicon), re_path(r'^$', index)]
