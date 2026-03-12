from tf.app import use

# Load SBLGNT corpus using use() - same approach as in other scripts
A = use("CenterBLC/SBLGNT", version="2022", hoist=globals())

print("=" * 60)
print("Unique values for all features in SBLGNT corpus")
print("=" * 60 + "\n")

# Get all available features using dir() - same approach as in other scripts
all_features = [attr for attr in dir(F) if not attr.startswith('_')]

print(f"Found features: {len(all_features)}\n")

# Get sample nodes for each type to test features
# Use F.otype.s() to get all nodes of a specific type, same as in other scripts
sample_nodes = {}
for node_type in ['word', 'verse', 'clause', 'book', 'chapter', 'sentence']:
    try:
        nodes = F.otype.s(node_type)
        if nodes:
            node_list = list(nodes)
            # Take first 1000 nodes as sample
            sample_nodes[node_type] = node_list[:1000]
            print(f"Loaded nodes of type '{node_type}': {len(sample_nodes[node_type])}")
    except Exception as e:
        print(f"Error loading nodes of type '{node_type}': {e}")
        continue

print(f"\nTotal node types with data: {len(sample_nodes)}\n")

# For each feature, collect unique values
for feat_name in sorted(all_features):
    feat_obj = getattr(F, feat_name, None)
    if feat_obj is None:
        continue
    
    # Check if feature has v() method
    if not hasattr(feat_obj, 'v'):
        continue

    # Try to get metadata/description if available
    # Text-Fabric features may have metadata in different attributes
    description = "no description"
    
    # Try to get description from API metadata
    try:
        # Method 1: Try through A.api.F
        if hasattr(A, 'api') and hasattr(A.api, 'F'):
            feat_api = getattr(A.api.F, feat_name, None)
            if feat_api:
                if hasattr(feat_api, 'metaData'):
                    meta = feat_api.metaData
                    if isinstance(meta, dict):
                        desc = meta.get('description', None) or meta.get('desc', None)
                        if desc:
                            description = desc
                # Also try direct attribute access
                if description == "no description" and hasattr(feat_api, 'description'):
                    desc = feat_api.description
                    if desc:
                        description = desc
    except Exception:
        pass
    
    # Method 2: Try through A.info() or similar methods
    if description == "no description":
        try:
            if hasattr(A, 'info'):
                info = A.info(feat_name)
                if info and isinstance(info, dict):
                    desc = info.get('description', None)
                    if desc:
                        description = desc
        except Exception:
            pass
    
    # Try different ways to get metadata from feature object
    if description == "no description":
        meta_attrs = ['metaData', 'meta', 'info', 'description']
        for attr_name in meta_attrs:
            if hasattr(feat_obj, attr_name):
                try:
                    meta = getattr(feat_obj, attr_name)
                    if isinstance(meta, dict):
                        desc = meta.get('description', None) or meta.get('desc', None)
                        if desc:
                            description = desc
                            break
                    elif isinstance(meta, str):
                        description = meta
                        break
                except Exception:
                    continue
    
    # If still no description, try to get it from feature name directly
    if description == "no description":
        # Some features have description as attribute
        if hasattr(feat_obj, '__doc__') and feat_obj.__doc__:
            description = feat_obj.__doc__.strip()
    
    values = set()
    
    # Try to find values by iterating through sample nodes
    # Start with word nodes (most common in SBLGNT), then try other types
    for node_type in ['word', 'verse', 'clause', 'book', 'chapter', 'sentence']:
        if node_type not in sample_nodes:
            continue
            
        for node in sample_nodes[node_type]:
            try:
                val = feat_obj.v(node)
                if val is not None:
                    # Handle empty strings
                    if val == "":
                        continue
                    # Handle list/tuple values
                    if isinstance(val, (list, tuple)):
                        for v in val:
                            if v is not None and v != "":
                                values.add(str(v))
                    else:
                        values.add(str(val))
            except (AttributeError, TypeError, ValueError):
                # Feature doesn't apply to this node type
                pass
            except Exception:
                # Other errors - skip
                pass
        
        # If we found values, we can continue to collect more from other node types
        # but we already have some data, so we can proceed

    # Filter empty/None values
    values = {v for v in values if v and v != "" and v != "None"}

    if values:
        sorted_values = sorted(values)
        print(f"🔹 {feat_name}")
        print(f"   Description: {description}")
        if len(sorted_values) <= 50:
            print(f"   Values ({len(sorted_values)}): {', '.join(sorted_values)}\n")
        else:
            print(f"   Values ({len(sorted_values)}): {', '.join(sorted_values[:50])} ... (and {len(sorted_values) - 50} more)\n")
    else:
        print(f"🔹 {feat_name} — no data\n")

print("✅ Done.")

