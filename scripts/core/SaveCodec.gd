class_name SaveCodec

# ---------------------------------------------------------------------------
# SaveCodec — turns game state into plain data (encode/decode) and plain data
# into text (to_json/from_json).
#
# encode walks a Resource's script variables and recurses into Arrays,
# Dictionaries and Resources. A Resource loaded from a file (a species .tres,
# a portrait) is stored as its resource_path. Non-Resource classes must be
# listed in _object_classes() with to_dict() and a static from_dict().
#
# Dictionary keys must be Strings so the data survives JSON.
# ---------------------------------------------------------------------------

const REF_KEY    := "$ref"
const SCRIPT_KEY := "$script"
const CLASS_KEY  := "$class"
const FLOAT_KEY  := "$f"


static func encode(value: Variant) -> Variant:
	match typeof(value):
		TYPE_OBJECT:
			return _encode_object(value)
		TYPE_ARRAY:
			var out: Array = []
			for v in value:
				out.append(encode(v))
			return out
		TYPE_DICTIONARY:
			var out := {}
			for k in value:
				out[k] = encode(value[k])
			return out
	return value


static func decode(data: Variant) -> Variant:
	match typeof(data):
		TYPE_ARRAY:
			var out: Array = []
			for v in data:
				out.append(decode(v))
			return out
		TYPE_DICTIONARY:
			if data.has(REF_KEY):
				return load(data[REF_KEY])
			if data.has(SCRIPT_KEY):
				return _decode_resource(data)
			if data.has(CLASS_KEY):
				return _object_classes()[data[CLASS_KEY]].from_dict(data["data"])
			var out := {}
			for k in data:
				out[k] = decode(data[k])
			return out
	return data


# JSON has one number type. Floats are wrapped as {"$f": x} so every bare
# number can come back as an int, and both round-trip exactly.
static func to_json(data: Variant) -> String:
	return JSON.stringify(_tag_floats(data), "", false, true)


static func from_json(text: String) -> Variant:
	return _untag_floats(JSON.parse_string(text))


static func _object_classes() -> Dictionary:
	return {"ChampionshipRecord": PromotionResource.ChampionshipRecord}


static func _encode_object(obj: Object) -> Variant:
	if obj is Resource:
		var path: String = obj.resource_path
		if path != "" and not path.contains("::"):
			return {REF_KEY: path}
		var props := {}
		for p in obj.get_property_list():
			if p["usage"] & PROPERTY_USAGE_SCRIPT_VARIABLE:
				props[p["name"]] = encode(obj.get(p["name"]))
		return {SCRIPT_KEY: obj.get_script().resource_path, "props": props}
	var classes := _object_classes()
	for name in classes:
		if obj.get_script() == classes[name]:
			return {CLASS_KEY: name, "data": obj.to_dict()}
	push_error("SaveCodec: cannot encode %s" % obj)
	return null


static func _decode_resource(data: Dictionary) -> Resource:
	var obj: Resource = load(data[SCRIPT_KEY]).new()
	var props: Dictionary = data["props"]
	for name in props:
		var value = decode(props[name])
		var current = obj.get(name)
		if current is Array and current.is_typed():
			var typed: Array = current.duplicate()
			typed.assign(value)
			value = typed
		obj.set(name, value)
	return obj


static func _tag_floats(v: Variant) -> Variant:
	match typeof(v):
		TYPE_FLOAT:
			return {FLOAT_KEY: v}
		TYPE_ARRAY:
			var out: Array = []
			for x in v:
				out.append(_tag_floats(x))
			return out
		TYPE_DICTIONARY:
			var out := {}
			for k in v:
				if typeof(k) != TYPE_STRING and typeof(k) != TYPE_STRING_NAME:
					push_error("SaveCodec: non-string key %s would not survive JSON" % str(k))
				out[str(k)] = _tag_floats(v[k])
			return out
	return v


static func _untag_floats(v: Variant) -> Variant:
	match typeof(v):
		TYPE_FLOAT:
			return int(v)
		TYPE_ARRAY:
			var out: Array = []
			for x in v:
				out.append(_untag_floats(x))
			return out
		TYPE_DICTIONARY:
			if v.size() == 1 and v.has(FLOAT_KEY):
				return float(v[FLOAT_KEY])
			var out := {}
			for k in v:
				out[k] = _untag_floats(v[k])
			return out
	return v
