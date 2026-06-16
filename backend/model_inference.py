"""
CycleGAN facade generation inference module.

Loads a pre-trained U-Net generator model and provides the semantic_to_facade()
function to convert semantic segmentation maps into building facade images.
"""

import io
import logging

import numpy as np
import torch
import torch.nn as nn
from PIL import Image

logger = logging.getLogger(__name__)

# ── Device ──────────────────────────────────────────────────────────────
DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")

# ── U-Net Generator (compatible with pytorch-CycleGAN-and-pix2pix) ──────


class UnetSkipConnectionBlock(nn.Module):
    """A skip-connection block in the U-Net architecture."""

    def __init__(
        self,
        outer_nc: int,
        inner_nc: int,
        input_nc: int | None = None,
        submodule: nn.Module | None = None,
        outermost: bool = False,
        innermost: bool = False,
        norm_layer: type[nn.Module] = nn.BatchNorm2d,
        use_dropout: bool = False,
    ):
        super().__init__()
        self.outermost = outermost
        use_bias = norm_layer == nn.InstanceNorm2d

        if input_nc is None:
            input_nc = outer_nc

        downconv = nn.Conv2d(
            input_nc, inner_nc, kernel_size=4, stride=2, padding=1, bias=use_bias
        )
        downrelu = nn.LeakyReLU(0.2, inplace=True)
        downnorm = norm_layer(inner_nc)
        uprelu = nn.ReLU(inplace=True)
        upnorm = norm_layer(outer_nc)

        if outermost:
            # Encoder -> Decoder -> Tanh (output)
            upconv = nn.ConvTranspose2d(
                inner_nc * 2, outer_nc, kernel_size=4, stride=2, padding=1
            )
            down = [downconv]
            up = [uprelu, upconv, nn.Tanh()]
            model = down + [submodule] + up
        elif innermost:
            # Innermost: no skip connection
            upconv = nn.ConvTranspose2d(
                inner_nc, outer_nc, kernel_size=4, stride=2, padding=1, bias=use_bias
            )
            down = [downrelu, downconv]
            up = [uprelu, upconv, upnorm]
            model = down + up
        else:
            # Intermediate layers: with skip connection
            upconv = nn.ConvTranspose2d(
                inner_nc * 2,
                outer_nc,
                kernel_size=4,
                stride=2,
                padding=1,
                bias=use_bias,
            )
            down = [downrelu, downconv, downnorm]
            up = [uprelu, upconv, upnorm]
            if use_dropout:
                up += [nn.Dropout(0.5)]

            model = down + [submodule] + up

        self.model = nn.Sequential(*model)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        if self.outermost:
            return self.model(x)
        # Skip connection: concatenate encoder and decoder outputs
        return torch.cat([x, self.model(x)], dim=1)


class UnetGenerator(nn.Module):
    """U-Net generator."""

    def __init__(
        self,
        input_nc: int = 3,
        output_nc: int = 3,
        num_downs: int = 5,
        ngf: int = 96,
        norm_layer: type[nn.Module] = nn.BatchNorm2d,
        use_dropout: bool = False,
    ):
        super().__init__()

        # Build from innermost outward
        unet_block = UnetSkipConnectionBlock(
            ngf * 8, ngf * 8, submodule=None, innermost=True, norm_layer=norm_layer
        )

        # Additional intermediate layers (num_downs - 5)
        for _ in range(num_downs - 5):
            unet_block = UnetSkipConnectionBlock(
                ngf * 8,
                ngf * 8,
                submodule=unet_block,
                norm_layer=norm_layer,
                use_dropout=use_dropout,
            )

        # Gradually reduce channel count
        unet_block = UnetSkipConnectionBlock(
            ngf * 4, ngf * 8, submodule=unet_block, norm_layer=norm_layer
        )
        unet_block = UnetSkipConnectionBlock(
            ngf * 2, ngf * 4, submodule=unet_block, norm_layer=norm_layer
        )
        unet_block = UnetSkipConnectionBlock(
            ngf, ngf * 2, submodule=unet_block, norm_layer=norm_layer
        )

        # Outermost layer
        self.model = UnetSkipConnectionBlock(
            output_nc,
            ngf,
            input_nc=input_nc,
            submodule=unet_block,
            outermost=True,
            norm_layer=norm_layer,
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.model(x)


# ── Model Loading (Singleton) ────────────────────────────────────────────

_model: nn.Module | None = None
_model_path: str = "models/latest_net_G.pth"


def _build_model() -> nn.Module:
    """Build a U-Net generator instance."""
    return UnetGenerator(input_nc=3, output_nc=3, num_downs=8, ngf=96)


def load_model(model_path: str | None = None) -> nn.Module:
    """Load the CycleGAN generator model.

    Args:
        model_path: Path to model weights, defaults to ``models/latest_net_G.pth``.

    Returns:
        A PyTorch model with loaded weights (eval mode).
    """
    global _model, _model_path

    path = model_path or _model_path
    if _model is not None and _model_path == path:
        return _model

    logger.info("Loading model from %s on %s ...", path, DEVICE)

    model = _build_model()
    state_dict = torch.load(path, map_location=DEVICE, weights_only=True)
    model.load_state_dict(state_dict)
    model.to(DEVICE)
    model.eval()

    _model = model
    _model_path = path
    return _model


# ── Preprocessing / Postprocessing ─────────────────────────────────────


def _preprocess(image: Image.Image, target_size: int = 256) -> torch.Tensor:
    """Convert a PIL image to a model input tensor (1, 3, H, W), range [-1, 1]."""
    image = image.convert("RGB")
    image = image.resize((target_size, target_size), Image.LANCZOS)
    img_array = np.array(image, dtype=np.float32) / 127.5 - 1.0  # [0,255] -> [-1,1]
    tensor = torch.from_numpy(img_array).permute(2, 0, 1).unsqueeze(0)  # HWC -> NCHW
    return tensor.to(DEVICE)


def _postprocess(tensor: torch.Tensor, fmt: str = "PNG") -> bytes:
    """Convert a model output tensor (1, 3, H, W) to image bytes."""
    tensor = tensor.detach().cpu().squeeze(0)  # (3, H, W)
    img_array = tensor.permute(1, 2, 0).numpy()  # CHW -> HWC
    img_array = np.clip((img_array + 1.0) * 127.5, 0, 255).astype(np.uint8)  # [-1,1] -> [0,255]
    img = Image.fromarray(img_array)
    buf = io.BytesIO()
    img.save(buf, format=fmt)
    return buf.getvalue()


# ── Public API ──────────────────────────────────────────────────────────


def semantic_to_facade(image_bytes: bytes, target_size: int = 256) -> bytes:
    """Convert an input semantic segmentation map to a generated building facade.

    Args:
        image_bytes: Input image binary data (PNG, JPG, etc.).
        target_size: Model input/output size (side pixels), default 256.

    Returns:
        Generated facade image binary data (PNG format).

    Raises:
        ValueError: Input data cannot be decoded as an image.
        RuntimeError: Model inference failed.
    """
    try:
        input_image = Image.open(io.BytesIO(image_bytes))
    except Exception as exc:
        raise ValueError(f"Unable to decode input image: {exc}") from exc

    model = load_model()

    try:
        input_tensor = _preprocess(input_image, target_size)
        with torch.no_grad():
            output_tensor = model(input_tensor)
        return _postprocess(output_tensor)
    except Exception as exc:
        logger.exception("Model inference failed")
        raise RuntimeError(f"Model inference failed: {exc}") from exc


# ── Simple Test ────────────────────────────────────────────────────────

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    # Generate a gray test image
    dummy = Image.new("RGB", (256, 256), color=(128, 128, 128))
    buf = io.BytesIO()
    dummy.save(buf, format="PNG")
    test_bytes = buf.getvalue()

    result = semantic_to_facade(test_bytes)
    print(f"Inference succeeded! Output size: {len(result)} bytes -> {len(result) / 1024:.1f} KB")
