"""
Low-memory loading for safetensors models.

The standard loader maps the whole file and then copies it, which on Windows needs
about twice the file size in free memory. When that runs out the process is killed
with an access violation that Python cannot catch. Reading one tensor at a time
needs little more than the finished model.
"""

import json
from pathlib import Path

import torch
from transformers import AutoConfig

_DTYPES = {
    "F32": torch.float32, "F16": torch.float16, "BF16": torch.bfloat16,
    "I64": torch.int64, "I32": torch.int32,
}


def load_streamed(model_class, path: str, device: str, dtype: torch.dtype):
    """Build model_class from path/model.safetensors on device, in dtype."""
    config = AutoConfig.from_pretrained(path)
    with torch.device("meta"):
        model = model_class(config)
    # Some layers overflow in half precision, and the model class names them
    keep_full = tuple(getattr(model, "_keep_in_fp32_modules", None) or ())

    with open(Path(path) / "model.safetensors", "rb") as f:
        header = json.loads(f.read(int.from_bytes(f.read(8), "little")))
        start = f.tell()
        for name, info in header.items():
            if name == "__metadata__":
                continue
            begin, end = info["data_offsets"]
            f.seek(start + begin)
            data = bytearray(end - begin)
            if f.readinto(data) != end - begin:
                raise OSError(f"{path}: model file is incomplete")
            tensor = torch.frombuffer(data, dtype=_DTYPES[info["dtype"]]).reshape(info["shape"])
            if tensor.is_floating_point():
                full = any(part in keep_full for part in name.split("."))
                tensor = tensor.to(device, torch.float32 if full else dtype, copy=True)
            else:
                tensor = tensor.to(device, copy=True)
            owner, _, attribute = name.rpartition(".")
            module = model.get_submodule(owner)
            if attribute in module._parameters:
                module._parameters[attribute] = torch.nn.Parameter(tensor, requires_grad=False)
            else:
                module._buffers[attribute] = tensor
    model.tie_weights()

    missing = [n for n, t in [*model.named_parameters(), *model.named_buffers()] if t.is_meta]
    if missing:
        raise ValueError(f"{path}: weights missing for {missing[:3]}")
    return model.eval()
