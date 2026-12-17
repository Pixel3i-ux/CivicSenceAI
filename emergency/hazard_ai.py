def predict_category(description):
    text = (description or "").lower()
    if any(word in text for word in ("pothole", "road", "sinkhole", "asphalt")):
        return "Road", "pothole"
    if any(word in text for word in ("pipe", "water", "leak", "sewage")):
        return "Water", "pipe burst" if "burst" in text else "water leak"
    if any(word in text for word in ("light", "wire", "transformer", "electric")):
        return "Electricity", "streetlight" if "light" in text else "live wire down"
    if any(word in text for word in ("garbage", "trash", "waste", "drain")):
        return "Sanitation", "garbage" if "garbage" in text or "trash" in text else "drain blockage"
    return "Other", "other"
