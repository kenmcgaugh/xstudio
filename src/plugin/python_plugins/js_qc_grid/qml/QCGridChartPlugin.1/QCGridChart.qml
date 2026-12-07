// SPDX-License-Identifier: Apache-2.0
import QtQuick.Controls.Basic
import QtQuick.Layouts
import QtQuick
import QtQuick.Effects

// These imports are necessary to have access to custom QML types that are
// part of the xSTUDIO UI implementation.
import xStudio 1.0
import xstudio.qml.models 1.0

// Our Overlay is based on an item that simply fills the 
// xSTUDIO viewport. Within this we draw the overlay graphics as required.
Item {

    // imageBoundary is the pixel coordinates of the area of the Viewport that
    // is covered by an image. If 'multiHUD' is true it means that multiple
    // images are on-screen (e.g. Grid compare mode) and the HUD items are 
    // already scaled to track each image. Otherwise the HUD item is scaled to
    // fit the whole of the viewport (so we can tuck HUD info into the corners
    // independently of image pan/zoom). For this plugin we always want to
    // track imageBoundary

    id: control
    width: multiHUD ? parent.width : imageBoundary.width
    height: multiHUD ? parent.height : imageBoundary.height
    x: multiHUD ? 0 : imageBoundary.x
    y: multiHUD ? 0 : imageBoundary.y

    XsModuleData {
        id: fieldchart_settings
        modelDataName: "fieldchart_settings"
    }

    XsAttributeValue {
        id: __opacity
        attributeTitle: "Opacity"
        model: fieldchart_settings
    }
    property alias fieldCharOpacity: __opacity.value

    Item {
        anchors.fill: parent

        // JS exr's are 4312x2272 and the vendor's QC grid is relative to that.
        // However we have modified the openexr reader to set the displayWindow
        // to 4096x2160 so that the exr's can A/B with the quicktimes. This means
        // that we need to scale up the QC grid so that the grid coordineats we see
        // match what the vendor sees.
        Image {
            id: im
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.verticalCenter: parent.verticalCenter
            width: parent.width * 4312/4096
            height: width * 2272/4312
            source: "qc_grid.svg"
            sourceSize: Qt.size(4312, 2272)
            mipmap: true
        }
    }

    opacity: fieldCharOpacity
}