from ipaddress import ip_address


class LocalProxyMiddleware:
    """Usa la IP que Nginx fija al reenviar una petición por loopback."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.META.get('REMOTE_ADDR') not in ('127.0.0.1', '::1'):
            request.META.pop('HTTP_X_FORWARDED_PROTO', None)
        else:
            try:
                client_ip = ip_address(request.META.get('HTTP_X_REAL_IP', ''))
            except ValueError:
                pass
            else:
                request.META['REMOTE_ADDR'] = str(client_ip)
        return self.get_response(request)
