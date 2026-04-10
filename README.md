# dynamic_hostgroup_updates

A small Python utility for Forward Enterprise that:

- fetches IP addresses from an NQE query
- validates that each item is a real IP address
- determines the latest processed snapshot for a Forward network
- creates or updates a host group alias for that snapshot

## Requirements

- Python 3.8+
- `requests` library

## Installation

Install dependencies with pip:

```bash
python3 -m pip install requests
```

## Usage

Run the script with the required Forward Enterprise credentials and identifiers:

```bash
python3 update_hostgroup.py \
  --api-key YOUR_API_KEY \
  --network-id 123456 \
  --query-id Q_abcdef1234567890 \
  --host-group-name my-host-group
```

The script will prompt for the API secret securely at runtime.

## Arguments

- `--api-key`: Forward Enterprise API key
- `--network-id`: Network ID used for the NQE query and latestProcessed snapshot lookup
- `--query-id`: NQE query ID that returns the IP Address column
- `--host-group-name`: Host group alias name to create or update

## What it does

1. Prompts for the Forward Enterprise API secret using `getpass`
2. Posts to `/api/nqe?networkId={network_id}` with the configured `queryId`
3. Extracts all values from the `IP Address` column and validates them as IP addresses
4. Fetches the latest processed snapshot from `/api/networks/{network_id}/snapshots/latestProcessed`
5. Sends a PUT to `/api/snapshots/{snapshot_id}/aliases/{group_name}` with the host group payload

## Error handling

- Raises an error if the NQE result is not a JSON object or if `items` is missing
- Raises an error if the `IP Address` column is missing from any item
- Raises an error if any extracted value is not a valid IPv4/IPv6 address
- Raises an authorization exception when the Forward Enterprise API returns `401` or `403`

## Notes

This script is intended for use only with the Forward Enterprise platform and relies on its API endpoints and expected response formats.
