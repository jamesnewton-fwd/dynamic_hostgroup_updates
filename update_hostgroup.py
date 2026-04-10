#!/usr/bin/env python3

import argparse
import getpass
import ipaddress
import requests

//When using with on-prem installations the base url must be changed.
API_BASE_URL = 'https://fwd.app'

class AuthorizationError(Exception):
    """Raised when an API request is rejected due to invalid credentials."""
    pass


def raise_for_authorization(response):
    if response.status_code in (401, 403):
        raise AuthorizationError(
            f'Authorization failed ({response.status_code}) for {response.request.method} {response.url}'
        )
    response.raise_for_status()


def parse_args():
    parser = argparse.ArgumentParser(description='Update host group with IP addresses from NQE query.')
    parser.add_argument('--api-key', required=True, help='API key for fwd.app')
    parser.add_argument('--network-id', type=int, required=True, help='Network ID for the NQE request')
    parser.add_argument('--query-id', required=True, help='Query ID for the NQE request')
    parser.add_argument('--host-group-name', required=True, help='Name of the host group to populate')
    return parser.parse_args()


def get_api_secret():
    return getpass.getpass('API secret: ')


def fetch_nqe_ips(api_key, api_secret, network_id, query_id):
    url = f'{API_BASE_URL}/api/nqe'
    params = {'networkId': network_id}
    payload = {
        'queryId': query_id,
        'queryOptions': {
            'offset': 0,
            'limit': 4000,
            'sortBy': {
                'columnName': 'IP Address',
                'order': 'ASC'
            },
            'itemFormat': 'JSON'
        }
    }

    response = requests.post(url, params=params, json=payload, auth=(api_key, api_secret))
    raise_for_authorization(response)
    return response.json()


def extract_ip_addresses(nqe_response):
    if not isinstance(nqe_response, dict):
        raise ValueError('NQE response must be a JSON object.')

    items = nqe_response.get('items')
    if items is None:
        raise ValueError('NQE response missing "items" field.')
    if not isinstance(items, list):
        raise ValueError('NQE response "items" field must be a list.')

    ip_field = 'IP Address'
    ip_addresses = []

    for index, item in enumerate(items, start=1):
        if not isinstance(item, dict):
            raise ValueError(f'Item at index {index} is not an object.')
        if ip_field not in item:
            raise ValueError(f'Missing required column "{ip_field}" in item at index {index}.')

        value = item[ip_field]
        if not isinstance(value, str):
            raise ValueError(f'Value for "{ip_field}" in item at index {index} must be a string.')

        try:
            ip_obj = ipaddress.ip_address(value)
        except ValueError:
            raise ValueError(f'Invalid IP address in "{ip_field}" at index {index}: {value}')

        ip_addresses.append(str(ip_obj))

    if not ip_addresses:
        raise ValueError(f'No IP addresses found in column "{ip_field}".')

    return ip_addresses


def get_latest_snapshot_id(api_key, api_secret, network_id):
    url = f'{API_BASE_URL}/api/networks/{network_id}/snapshots/latestProcessed'
    response = requests.get(url, auth=(api_key, api_secret))
    raise_for_authorization(response)
    data = response.json()

    if not isinstance(data, dict):
        raise ValueError('Snapshot response must be a JSON object.')
    if 'id' not in data:
        raise ValueError('Snapshot response missing "id" field.')

    snapshot_id = data['id']
    if not isinstance(snapshot_id, str):
        raise ValueError('Snapshot "id" must be a string.')

    return snapshot_id


def create_host_group(api_key, api_secret, snapshot_id, group_name, ip_addresses):
    url = f'{API_BASE_URL}/api/snapshots/{snapshot_id}/aliases/{group_name}'
    payload = {
        'type': 'HOSTS',
        'name': group_name,
        'values': ip_addresses
    }

    response = requests.put(url, json=payload, auth=(api_key, api_secret))
    raise_for_authorization(response)
    return response.json()


def main():
    args = parse_args()
    api_secret = get_api_secret()

    # Fetch NQE IP addresses
    response = fetch_nqe_ips(args.api_key, api_secret, args.network_id, args.query_id)
    ips = extract_ip_addresses(response)
    print(f'Extracted {len(ips)} IP addresses from NQE query.')

    # Get latest snapshot ID
    snapshot_id = get_latest_snapshot_id(args.api_key, api_secret, args.network_id)
    print(f'Latest snapshot ID: {snapshot_id}')

    # Create host group with extracted IP addresses
    result = create_host_group(args.api_key, api_secret, snapshot_id, args.host_group_name, ips)
    print('Host group created successfully.')
    print('Response:')
    print(result)

if __name__ == '__main__':
    main()