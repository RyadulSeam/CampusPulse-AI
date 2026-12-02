import pytest
from fastapi import Request
import ipaddress
import os
from api.main import _trusted_proxies, _is_trusted_proxy, _client_ip

def test_trusted_proxies_parsing(monkeypatch):
    # Test empty
    monkeypatch.delenv("CAMPUSPULSE_TRUSTED_PROXIES", raising=False)
    assert _trusted_proxies() == []

    # Test single IPv4 CIDR and IP
    monkeypatch.setenv("CAMPUSPULSE_TRUSTED_PROXIES", "10.0.0.0/8, 192.168.1.1")
    nets = _trusted_proxies()
    assert len(nets) == 2
    assert ipaddress.ip_network("10.0.0.0/8") in nets
    assert ipaddress.ip_network("192.168.1.1/32") in nets

    # Test IPv6
    monkeypatch.setenv("CAMPUSPULSE_TRUSTED_PROXIES", "2001:db8::/32")
    nets = _trusted_proxies()
    assert len(nets) == 1
    assert ipaddress.ip_network("2001:db8::/32") in nets

    # Test invalid entries are ignored gracefully
    monkeypatch.setenv("CAMPUSPULSE_TRUSTED_PROXIES", "invalid-ip, 10.0.0.1/32")
    nets = _trusted_proxies()
    assert len(nets) == 1

def test_is_trusted_proxy(monkeypatch):
    monkeypatch.setenv("CAMPUSPULSE_TRUSTED_PROXIES", "192.168.1.100, 10.0.0.0/24")
    assert _is_trusted_proxy("192.168.1.100") is True
    assert _is_trusted_proxy("10.0.0.50") is True
    assert _is_trusted_proxy("192.168.2.1") is False
    assert _is_trusted_proxy("not-an-ip") is False

class MockClient:
    def __init__(self, host):
        self.host = host

class MockRequest:
    def __init__(self, client_host, headers=None):
        self.client = MockClient(client_host) if client_host else None
        self.headers = headers or {}

def test_client_ip_extraction(monkeypatch):
    monkeypatch.setenv("CAMPUSPULSE_TRUSTED_PROXIES", "10.0.0.1")

    # 1. Direct request from untrusted client with spoofed header -> should ignore header
    req = MockRequest("1.2.3.4", {"x-forwarded-for": "8.8.8.8"})
    assert _client_ip(req) == "1.2.3.4"

    # 2. Direct request from trusted proxy with X-Forwarded-For -> should extract client IP
    req = MockRequest("10.0.0.1", {"x-forwarded-for": "203.0.113.195, 10.0.0.1"})
    assert _client_ip(req) == "203.0.113.195"

    # 3. Direct request from trusted proxy with X-Real-IP -> should extract IP
    req = MockRequest("10.0.0.1", {"x-real-ip": "203.0.113.50"})
    assert _client_ip(req) == "203.0.113.50"

    # 4. Direct request from trusted proxy with malformed X-Forwarded-For -> should fallback or pick valid
    req = MockRequest("10.0.0.1", {"x-forwarded-for": "not-an-ip, 203.0.113.195"})
    assert _client_ip(req) == "203.0.113.195"

    # 5. No client host
    req = MockRequest(None, {"x-forwarded-for": "203.0.113.195"})
    assert _client_ip(req) == "unknown"
