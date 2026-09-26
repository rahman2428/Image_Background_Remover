from rembg import new_session, remove

import storage


MODEL_TYPES = {"u2net", "birefnet-general", "isnet-general-use"}
sessions = {}


def get_session(model_type):
    model_name = model_type if model_type in MODEL_TYPES else "birefnet-general"
    if model_name not in sessions:
        sessions[model_name] = new_session(model_name)
    return sessions[model_name]


def remove_background(image_bytes, model_type):
    return remove(
        image_bytes,
        session=get_session(model_type),
        alpha_matting=False,
    )


def process_remove_bg(input_key, output_key, model_type):
    try:
        image_bytes = storage.download_bytes(input_key)
        output_bytes = remove_background(image_bytes, model_type)
        storage.upload_bytes(output_bytes, output_key, "image/png")
        return output_key
    finally:
        try:
            storage.delete_object(input_key)
        except Exception:
            pass