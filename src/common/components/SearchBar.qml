import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Rectangle {
    id: searchBarRoot
    color: "#f0f0f0"
    property int playlistId: -1

    // A search does not carry over to another playlist or to the library
    onPlaylistIdChanged: {
        if (searchField.text !== "") {
            searchField.text = "";
        } else if (playlistId === -1) {
            // The library may still show the results of an earlier search
            backend.library.searchSongs("", playlistId);
        }
    }

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 10
        spacing: 5

        RowLayout {
            Layout.fillWidth: true

            TextField {
                id: searchField
                Layout.fillWidth: true
                placeholderText: "Search library or playlist"
                font.pixelSize: 16

                onTextChanged: {
                    if (playlistId === -1) {
                        backend.library.playlistMode = false;
                    }
                    backend.library.searchSongs(text, playlistId);
                }
            }

            Button {
                text: "Clear"
                onClicked: {
                    searchField.text = "";
                }
            }

            Button {
                text: "Create Playlist"
                onClicked: {
                    createPlaylistDialog.open();
                }
            }

            Button {
                text: "?"
                onClicked: {
                    helpDialog.open();
                }
            }
        }

        Label {
            id: queryExampleLabel
            readonly property string error: backend.library.searchError
            Layout.fillWidth: true
            elide: Text.ElideRight
            text: error || "Examples: artist:\"The Knife\", (genre:Hyperpop OR genre:\"Bubblegum Bass\") AND date:>2020, !genre:jazz"
            font.italic: true
            color: error ? "#b00020" : "#666666"
            font.pixelSize: 12
        }
    }

    // Dialog for creating a new playlist
    Dialog {
        id: createPlaylistDialog
        title: "Create Playlist"
        modal: true
        parent: Overlay.overlay
        anchors.centerIn: parent
        width: 400

        readonly property string queryError: dynamicPlaylistCheck.checked ? backend.library.validateQuery(playlistQueryField.text) : ""
        onQueryErrorChanged: standardButton(Dialog.Ok).enabled = !queryError

        ColumnLayout {
            width: parent.width

            Label {
                text: "Playlist Name:"
            }

            TextField {
                id: playlistNameField
                Layout.fillWidth: true
                placeholderText: "Enter playlist name"
            }

            CheckBox {
                id: dynamicPlaylistCheck
                text: "Dynamic Playlist"
                checked: searchField.text !== ""
            }

            Label {
                text: "Query:"
                visible: dynamicPlaylistCheck.checked
            }

            TextField {
                id: playlistQueryField
                Layout.fillWidth: true
                text: searchField.text
                visible: dynamicPlaylistCheck.checked
                placeholderText: "Enter search query"
            }

            Label {
                Layout.fillWidth: true
                text: createPlaylistDialog.queryError
                visible: text !== ""
                color: "#b00020"
                wrapMode: Text.WordWrap
            }
        }

        standardButtons: Dialog.Ok | Dialog.Cancel

        onAccepted: {
            if (playlistNameField.text.trim() !== "") {
                backend.library.createPlaylist(playlistNameField.text, dynamicPlaylistCheck.checked ? playlistQueryField.text : "", dynamicPlaylistCheck.checked);
                playlistNameField.text = "";
                playlistQueryField.text = "";
            }
        }
    }
}
