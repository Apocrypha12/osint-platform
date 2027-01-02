# piilocal-intel

Standalone OSINT intelligence tool for personal investigations.

**No external dependencies. All processing local. Privacy-first.**

## Installation

```bash
pip install piilocal-intel
```

## Usage

### Phone Lookup
```bash
piilocal-intel phone 773-555-0117
piilocal-intel phone 773-555-0117 --format json
piilocal-intel phone 773-555-0117 --format csv --output result.csv
```

### DEA Validation
```bash
piilocal-intel dea BB1234563
piilocal-intel dea BB1234563 --format json
```

### Vehicle VIN
```bash
piilocal-intel vin 1HGCM82633A004352
piilocal-intel vin 1HGCM82633A004352 --format html --output vehicle.html
```

### Address Normalization & Geocoding
```bash
piilocal-intel address "4412 N Oakley Ave, Chicago, IL 60625"
piilocal-intel address "4412 N Oakley Ave, Chicago, IL 60625" --format markdown
```

### Email Verification
```bash
piilocal-intel email test@example.com
piilocal-intel email test@example.com --format csv
```

### Vehicle Recalls (NHTSA)
```bash
piilocal-intel recalls Honda Accord 2003
piilocal-intel recalls Honda Accord 2003 --format json
```

### Name Aliases
```bash
piilocal-intel alias "James Robert Smith"
piilocal-intel alias "James Robert Smith" --format markdown --output aliases.md
```

## Output Formats

- `json` - Structured JSON (default)
- `csv` - Comma-separated values
- `markdown` - Markdown table format
- `html` - Standalone HTML document

## Modules

| Module | Purpose | Source |
|--------|---------|--------|
| phone | NANP parsing, regional lookup | Local (NANP spec) |
| dea | DEA checksum validation | Local (DEA format) |
| vin | VIN decoding, vehicle info | NHTSA vPIC (free, official) |
| address | Address normalization, geocoding | US Census (free, official) |
| email | Email verification, DNS checks | Cloudflare DoH (free) |
| recalls | Vehicle safety recalls | NHTSA (free, official) |
| alias | Name variant generation | Local (nickname database) |

## Privacy

- **All processing local** - No cloud required
- **No tracking** - No phone-home or analytics
- **Standalone** - Works offline (except NHTSA/Census/NHTSA/Cloudflare DNS)
- **Open source** - All code visible, verifiable

## Legal

This tool is for:
- Self-research and personal investigation
- Educational purposes
- Defensive security work with authorization
- Authorized OSINT/investigative work

This tool is **NOT** for:
- Consumer Reports under FCRA (employment, credit, tenancy decisions)
- Fraudulent or illegal activity
- Privacy violations
- Unauthorized surveillance

Use responsibly. Verify all findings independently.

## License

MIT
