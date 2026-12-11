from django.test import RequestFactory, SimpleTestCase, override_settings

from BiologiaComputacional.middleware import LocalProxyMiddleware


@override_settings(SECURE_PROXY_SSL_HEADER=('HTTP_X_FORWARDED_PROTO', 'https'))
class LocalProxyMiddlewareTests(SimpleTestCase):
    def setUp(self):
        self.factory = RequestFactory()
        self.middleware = LocalProxyMiddleware(lambda request: request)

    def test_accepts_scheme_and_client_ip_from_loopback(self):
        request = self.factory.get(
            '/', REMOTE_ADDR='127.0.0.1', HTTP_X_FORWARDED_PROTO='https',
            HTTP_X_REAL_IP='2001:db8::10',
        )

        self.middleware(request)

        self.assertTrue(request.is_secure())
        self.assertEqual(request.META['REMOTE_ADDR'], '2001:db8::10')

    def test_ignores_proxy_headers_from_non_loopback(self):
        request = self.factory.get(
            '/', REMOTE_ADDR='192.0.2.10', HTTP_X_FORWARDED_PROTO='https',
            HTTP_X_REAL_IP='192.0.2.20',
        )

        self.middleware(request)

        self.assertFalse(request.is_secure())
        self.assertEqual(request.META['REMOTE_ADDR'], '192.0.2.10')

    def test_keeps_peer_address_if_forwarded_ip_is_invalid(self):
        request = self.factory.get(
            '/', REMOTE_ADDR='127.0.0.1', HTTP_X_REAL_IP='192.0.2.10, 192.0.2.20',
        )

        self.middleware(request)

        self.assertEqual(request.META['REMOTE_ADDR'], '127.0.0.1')
