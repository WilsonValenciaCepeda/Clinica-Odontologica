class NgrokSkipWarningMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        # Agregar el header para saltar la advertencia de ngrok
        response['ngrok-skip-browser-warning'] = 'true'
        return response