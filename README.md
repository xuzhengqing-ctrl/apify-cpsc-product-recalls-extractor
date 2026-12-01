US CPSC Consumer Product Recalls Extractor

Extract structured US consumer product safety recalls directly from the official US Consumer Product Safety Commission (CPSC) SaferProducts.gov Recall Retrieval REST API. Captures recall numbers, announcement dates, affected product names, model numbers, UPC barcodes, estimated affected unit volumes, safety hazards, injury reports, consumer remedies, manufacturers, importers, distributors, retailers, countries of manufacture, product photos, and official CPSC notice links. Built for ecommerce compliance teams, retail supply chain managers, product liability law firms, insurance underwriters, and brand safety monitors.

Key Features

1. Dual-Field Keyword Discovery: Searches both ProductName and RecallTitle in parallel and merges results automatically so recalls with differing product and headline phrasing are never missed.
2. Full Supply Chain & Catalog Metadata: Extracts structured arrays for UPC codes, manufacturers, importers, distributors, retailers, manufacturing countries, hazards, remedy options, and consumer contact details alongside parsed numeric unit estimates.
3. Compliance & Liability Filters: Filter by retailer (such as Amazon, Walmart, Target, Costco), manufacturer, hazard keyword, product category, country of origin, UPC barcode, direct recall numbers, recency window in days, UPC availability, or recalls with reported injuries.
4. Fast and Proxy-Free: Queries the official US federal CPSC JSON API directly with zero API key setup, zero browser overhead, and minimal compute cost.

Common Use Cases

1. Ecommerce & Retail Catalog Compliance: Poll recent CPSC recalls on a schedule and match product names, models, or UPC codes against Amazon, Shopify, or retail store inventories.
2. Product Liability & Legal Monitoring: Filter recalls with reported injuries and high affected unit counts for class-action research and insurance risk tracking.
3. Supply Chain & Brand Risk Intelligence: Track recall patterns by manufacturer, importer, retail channel, hazard type, and country of manufacture.

Output Fields

Each exported record includes: recallId, recallNumber, recallDate, lastPublishDate, title, description, productNames, productNamesSummary, productModels, productTypes, productUpcs, upcCount, unitsAffectedText, unitsAffectedEstimate, hazards, hazardsSummary, injuries, hasReportedInjuries, remedies, remedyOptions, remedyOptionsSummary, manufacturers, manufacturersSummary, importers, distributors, retailers, retailersSummary, soldAtLabel, manufacturerCountries, consumerContact, imageUrl, allImageUrls, inconjunctionUrls, recallUrl.
