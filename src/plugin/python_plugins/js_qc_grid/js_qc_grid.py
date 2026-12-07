#!/bin/env python
# SPDX-License-Identifier: Apache-2.0

from xstudio.plugin import HUDPlugin
from xstudio.core import KeyboardModifier

qml_folder_name = "qml/QCGridChartPlugin.1"

overlay_qml = """
QCGridChart {
}
"""

class QCGridChart(HUDPlugin):

    def __init__(self, connection):

        HUDPlugin.__init__(
            self,
            connection,
            "Field Charts",
            qml_folder=qml_folder_name)

        # attribute to hold the current mask safety
        self.opacity = self.add_attribute(
            "Opacity",
            1.0,
            {
                "float_scrub_min": 0.0,
                "float_scrub_max": 1.0,
                "float_scrub_step": 0.1,
                "float_display_decimals": 1
            },
            register_as_preference=True)

        self.opacity.expose_in_ui_attrs_group(["qcgrid_settings"])
        self.opacity.set_tool_tip("Sets the opacity of the QC grid chart")

        # here we provide the QML code to instance the item that will draw
        # the overlay graphics
        self.hud_element_qml(overlay_qml)

        # expose our attributes in the UI layer
        self.connect_to_ui()

        self.shortcut_id = self.register_hotkey(
            self.toggle,
            "G",
            KeyboardModifier.AltModifier,
            "Toggle Visibility",
            "Toggle visibility of the QC grid chart.",
            auto_repeat=False,
            component="Field Charts",
            context=None)

    def toggle(self, is_press, context):
        if not is_press: return
        self.toggle_attr.set_value(not self.toggle_attr.value())


# This method is required by xSTUDIO
def create_plugin_instance(connection):
    return QCGridChart(connection)


if __name__=="__main__":

    XSTUDIO = Connection(auto_connect=True)
    qc_grid_instance = create_plugin_instance(XSTUDIO)
    XSTUDIO.process_events_forever()