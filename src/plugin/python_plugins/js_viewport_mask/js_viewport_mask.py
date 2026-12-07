#!/bin/env python
# SPDX-License-Identifier: Apache-2.0

from xstudio.connection import Connection
from xstudio.plugin import MaskPlugin
from xstudio.core import JsonStore, change_attribute_event_atom
from xstudio.core import Mask, VectorMask, AttributeRole, KeyboardModifier
import sys
import os
from xstudio.core import event_atom, show_atom, viewport_atom
from xstudio.api.session.media import Media, MediaSource
import json

class JSMaskPlugin(MaskPlugin):

    def __init__(self, connection):

        MaskPlugin.__init__(
            self,
            connection,
            "Mask",
            per_media_masks=False)

        self.outer_mask_aspect_ratio = self.add_attribute(
            "Outer Mask Aspect Ratio",
            1.90,
            {
                "float_scrub_min": 1.33,
                "float_scrub_max": 2.40,
                "float_scrub_step": 0.01,
                "float_display_decimals": 2
            },
            preference_path="/plugin/weta/mask/outer_mask_aspect_ratio")
        self.outer_mask_aspect_ratio.set_redraw_viewport_on_change(True)
        self.outer_mask_aspect_ratio.set_role_data("tooltip", "Sets the outer mask aspect ratio")
        self.add_hud_settings_attribute(self.outer_mask_aspect_ratio)

        self.outer_safety_percent = self.add_attribute(
            "Outer Safety Percent",
            0.0,
            {
                "float_scrub_min": 0.0,
                "float_scrub_max": 20.0,
                "float_scrub_step": 0.1,
                "float_display_decimals": 1
            },
            preference_path="/plugin/weta/mask/outer_safety_percent")
        self.outer_safety_percent.set_redraw_viewport_on_change(True)
        self.outer_safety_percent.set_role_data("tooltip", "Sets the percentage of the image that is outside the outer mask area.")
        self.add_hud_settings_attribute(self.outer_safety_percent)

        self.inner_mask_aspect_ratio = self.add_attribute(
            "Inner Mask Aspect Ratio",
            2.39,
            {
                "float_scrub_min": 1.33,
                "float_scrub_max": 2.40,
                "float_scrub_step": 0.01,
                "float_display_decimals": 2
            },
            preference_path="/plugin/weta/mask/inner_mask_aspect_ratio")
        self.inner_mask_aspect_ratio.set_redraw_viewport_on_change(True)
        self.inner_mask_aspect_ratio.set_role_data("tooltip", "Sets the inner mask aspect ratio")
        self.add_hud_settings_attribute(self.inner_mask_aspect_ratio)

        self.inner_safety_percent = self.add_attribute(
            "Inner Safety Percent",
            0.0,
            {
                "float_scrub_min": 0.0,
                "float_scrub_max": 20.0,
                "float_scrub_step": 0.1,
                "float_display_decimals": 1
            },
            preference_path="/plugin/weta/mask/inner_safety_percent")
        self.inner_safety_percent.set_redraw_viewport_on_change(True)
        self.inner_safety_percent.set_role_data("tooltip", "Sets the percentage of the image that is outside the inner mask area.")
        self.add_hud_settings_attribute(self.inner_safety_percent)

        # attribute to hold the hidden area opacity
        self.hidden_area_opacity = self.add_attribute(
            "Hidden Area Opacity",
            1.0,
            {
                "float_scrub_min": 0.0,
                "float_scrub_max": 1.0,
                "float_scrub_step": 0.1,
                "float_display_decimals": 1
            },
            preference_path="/plugin/weta/mask/mask_opacity")
        self.hidden_area_opacity.set_redraw_viewport_on_change(True)
        self.add_hud_settings_attribute(self.hidden_area_opacity)

        self.show_decorations = self.add_attribute(
            "Show Mask Decorations",
            True,
            preference_path="/plugin/weta/mask/show_decorations")
        self.show_decorations.set_redraw_viewport_on_change(True)
        self.add_hud_settings_attribute(self.show_decorations)

        self.include_labels = self.add_attribute(
            "Enable Mask Labels",
            True,
            preference_path="/plugin/weta/mask/include_labels")
        self.include_labels.set_redraw_viewport_on_change(True)
        self.add_hud_settings_attribute(self.include_labels)

        self.label_size = self.add_attribute(
            "Label Size",
            12.0,
            {
                "float_scrub_min": 5.0,
                "float_scrub_max": 20.0,
                "float_scrub_step": 0.1,
                "float_display_decimals": 1
            },
            preference_path="/plugin/weta/mask/mask_label_size")
        self.label_size.set_redraw_viewport_on_change(True)
        self.add_hud_settings_attribute(self.label_size)

        self.include_lines = self.add_attribute(
            "Enable Mask Lines",
            True,
            preference_path="/plugin/weta/mask/include_lines")
        self.include_lines.set_redraw_viewport_on_change(True)
        self.add_hud_settings_attribute(self.include_lines)

        # attribute to hold the current mask line thickness
        self.line_thickness = self.add_attribute(
            "Mask Line Thickness",
            1.0,
            {
                "float_scrub_min": 0.5,
                "float_scrub_max": 10.0,
                "float_scrub_step": 0.25,
                "float_display_decimals": 2
            },
            preference_path="/plugin/weta/mask/mask_line_thickness")
        self.line_thickness.set_tool_tip("Sets the thickness of the masking lines")
        self.line_thickness.set_redraw_viewport_on_change(True)
        self.add_hud_settings_attribute(self.line_thickness)

        # attribute to hold the current mask line opacity
        self.line_opacity = self.add_attribute(
            "Mask Line Opacity",
            1.0,
            {
                "float_scrub_min": 0.0,
                "float_scrub_max": 1.0,
                "float_scrub_step": 0.1,
                "float_display_decimals": 1
            },
            preference_path="/plugin/weta/mask/mask_line_opacity")
        self.line_opacity.set_redraw_viewport_on_change(True)
        self.add_hud_settings_attribute(self.line_opacity)

        self.mask_state = self.add_attribute(
            "mask_state",
            0,
            preference_path="/plugin/weta/mask/mask_state")

        # Register the mask cycle hotkey
        self.cycle_mask_hotkey = self.register_hotkey(
            self.cycle_mask_cb,  # the callback
            'M',
            default_modifier=KeyboardModifier.NoModifier,
            hotkey_name="Cycle Masks",
            description="Hit this key to cycle the masks visibility",
            auto_repeat=False,
            component="Viewport",
            context="any")

        # Register the mask decorations hotkey
        self.decorate_mask_hotkey = self.register_hotkey(
            self.decorate_mask_cb,  # the callback
            'M',
            default_modifier=KeyboardModifier.MetaModifier,
            hotkey_name="Mask Decorations",
            description="Hit this key to show mask decorations",
            auto_repeat=False,
            component="Viewport",
            context="any")

        # expose our attributes in the UI layer
        self.connect_to_ui()

    def cycle_mask_cb(self, activated, context):
        if activated:
            state = self.mask_state.value()
            state = (state + 1) % 3
            self.mask_state.set_value(state)
            if state:
                self.toggle_attr.set_value(True)
            else:
                self.toggle_attr.set_value(False)

    def decorate_mask_cb(self, activated, context):
        if activated:
            self.show_decorations.set_value(not self.show_decorations.value())

    def attribute_changed(self, attr, role):
        MaskPlugin.attribute_changed(self, attr, role)
        
    def static_masks(self):
        # This method is called by the base class.
        if self.mask_state.value() == 1:
            safety = self.outer_safety_percent.value()/100.0
            aspc = 1.0/self.outer_mask_aspect_ratio.value()
            label = "Outer"
        elif self.mask_state.value() == 2:
            safety = self.inner_safety_percent.value()/100.0
            aspc = 1.0/self.inner_mask_aspect_ratio.value()
            label = "Inner"
        else:
            safety = 0.0
            aspc = 1.0
            label = ""

        if self.show_decorations.value():
            line_opacity = self.line_opacity.value() if \
                self.include_lines.value() else 0.0
            label = "{:.2f}".format(1.0/aspc) if \
                self.include_labels.value() else ""
        else:
            line_opacity = 0.0
            label = ""

        rt = Mask(left=-1.0+safety,
                  right=1.0-safety,
                  top=aspc-safety*aspc,
                  bottom=safety*aspc-aspc,
                  line_thickness=self.line_thickness.value(),
                  line_opacity=line_opacity,
                  mask_opacity=self.hidden_area_opacity.value(),
                  label=label,
                  label_size=self.label_size.value(),
                  auto_fit=False)
        return rt


# This method is required by xSTUDIO
def create_plugin_instance(connection):
    return JSMaskPlugin(connection)
