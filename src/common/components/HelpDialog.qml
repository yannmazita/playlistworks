import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Dialog {
    id: helpDialogRoot
    title: "Help - Query Syntax"
    modal: true
    anchors.centerIn: parent
    width: 600
    height: 500
    standardButtons: Dialog.Close

    ScrollView {
        anchors.fill: parent
        clip: true

        ColumnLayout {
            width: helpDialogRoot.width - 40
            spacing: 10

            Text {
                Layout.fillWidth: true
                text: "Query Syntax for Dynamic Playlists"
                font.pixelSize: 18
                font.bold: true
            }

            Rectangle {
                Layout.fillWidth: true
                color: "#d0d0d0"
            }

            Text {
                Layout.fillWidth: true
                text: "Basic Search"
                font.pixelSize: 16
                font.bold: true
            }

            Text {
                Layout.fillWidth: true
                text: "A word without a field name is searched in the title, artist, album, genre and album artist. With several words, each one has to be found."
                wrapMode: Text.WordWrap
            }

            Text {
                Layout.fillWidth: true
                text: "Examples: beatles, rock, knife heartbeats"
                wrapMode: Text.WordWrap
                font.italic: true
            }

            Rectangle {
                Layout.fillWidth: true
                color: "#d0d0d0"
                Layout.topMargin: 5
            }

            Text {
                Layout.fillWidth: true
                text: "Structured Queries"
                font.pixelSize: 16
                font.bold: true
            }

            Text {
                Layout.fillWidth: true
                text: "Common Fields:"
                font.bold: true
            }
            Text {
                text: "These are known common fields, any metadata field in your audio files can be searched"
                font.italic: true
                color: "#666666"
                font.pixelSize: 12
            }

            GridLayout {
                Layout.fillWidth: true
                columns: 2
                columnSpacing: 10
                rowSpacing: 5

                Text {
                    text: "title"
                    font.bold: true
                }
                Text {
                    text: "Song title (text)"
                }

                Text {
                    text: "artist"
                    font.bold: true
                }
                Text {
                    text: "Artist name (text)"
                }

                Text {
                    text: "album"
                    font.bold: true
                }
                Text {
                    text: "Album name (text)"
                }

                Text {
                    text: "genre"
                    font.bold: true
                }
                Text {
                    text: "Music genre (text)"
                }

                Text {
                    text: "date"
                    font.bold: true
                }
                Text {
                    text: "Release year (number)"
                }

                Text {
                    text: "track, disc, bpm"
                    font.bold: true
                }
                Text {
                    text: "Track number, disc number, tempo (numbers)"
                }

                Text {
                    text: "length, rating"
                    font.bold: true
                }
                Text {
                    text: "Length in seconds, rating from 0 to 5 (numbers)"
                }

                Text {
                    text: "path"
                    font.bold: true
                }
                Text {
                    text: "File path (text)"
                }
            }

            Text {
                Layout.fillWidth: true
                text: "Comparison Operators:"
                font.bold: true
                Layout.topMargin: 5
            }

            GridLayout {
                Layout.fillWidth: true
                columns: 2
                columnSpacing: 10
                rowSpacing: 5

                Text {
                    text: ":, ="
                    font.bold: true
                }
                Text {
                    text: "Contains the text, or equals the number"
                }

                Text {
                    text: "!="
                    font.bold: true
                }
                Text {
                    text: "Opposite of =, also finds songs without the field"
                }

                Text {
                    text: "<, <="
                    font.bold: true
                }
                Text {
                    text: "Less than, less than or equal"
                }

                Text {
                    text: ">, >="
                    font.bold: true
                }
                Text {
                    text: "Greater than, greater than or equal"
                }
            }

            Text {
                Layout.fillWidth: true
                text: "Logical Operators:"
                font.bold: true
                Layout.topMargin: 5
            }

            GridLayout {
                Layout.fillWidth: true
                columns: 2
                columnSpacing: 10
                rowSpacing: 5

                Text {
                    text: "and"
                    font.bold: true
                }
                Text {
                    text: "Both conditions must be true"
                }

                Text {
                    text: "or"
                    font.bold: true
                }
                Text {
                    text: "At least one condition must be true"
                }

                Text {
                    text: "!, NOT"
                    font.bold: true
                }
                Text {
                    text: "The condition must be false (NOT in upper case)"
                }

                Text {
                    text: "( )"
                    font.bold: true
                }
                Text {
                    text: "Parentheses for grouping expressions"
                }
            }

            Text {
                Layout.fillWidth: true
                text: "Query Structure:"
                font.bold: true
                Layout.topMargin: 5
            }

            Text {
                Layout.fillWidth: true
                text: "field:[operator]value [logical_operator field:[operator]value]..."
                font.family: "Courier"
                wrapMode: Text.WordWrap
            }

            Text {
                Layout.fillWidth: true
                text: "Without quotes, a value ends at the first space and matches any text containing it. In single or double quotes, it has to match the whole text: \"value\" or 'value'"
                wrapMode: Text.WordWrap
            }

            Text {
                Layout.fillWidth: true
                text: "Examples:"
                font.bold: true
                Layout.topMargin: 10
            }

            Rectangle {
                Layout.fillWidth: true
                color: "#f0f0f0"
                Layout.preferredHeight: examplesColumn.height + 20
                radius: 5

                ColumnLayout {
                    id: examplesColumn
                    anchors.left: parent.left
                    anchors.right: parent.right
                    anchors.top: parent.top
                    anchors.margins: 10
                    spacing: 10

                    Text {
                        Layout.fillWidth: true
                        text: "artist:\"Depeche Mode\" and date:<1990"
                        font.family: "Courier"
                        wrapMode: Text.WordWrap
                    }

                    Text {
                        Layout.fillWidth: true
                        text: "(genre:Hyperpop OR genre:\"Bubblegum Bass\") AND date:>2020"
                        font.family: "Courier"
                        wrapMode: Text.WordWrap
                    }

                    Text {
                        Layout.fillWidth: true
                        text: "!genre:jazz"
                        font.family: "Courier"
                        wrapMode: Text.WordWrap
                    }

                    Text {
                        Layout.fillWidth: true
                        text: "artist:Cool and !artist=\"LL Cool J\""
                        font.family: "Courier"
                        wrapMode: Text.WordWrap
                    }
                }
            }

            Text {
                Layout.fillWidth: true
                text: "Tips:"
                font.bold: true
                Layout.topMargin: 10
            }

            Text {
                Layout.fillWidth: true
                text: "• Any other tag of your files can be searched by its name (composer:Glass)\n• Upper and lower case are the same, except for accented letters\n• For exact matches, use quotes (artist:\"The Knife\")\n• For partial matches, don't use quotes (artist:knife)\n• To find several words in a field, repeat it (title:love title:song)\n• A field without a value finds songs that have it (rating:)\n• Quote words like and, or, and values with parentheses\n• Use parentheses to control the order of evaluation"
                wrapMode: Text.WordWrap
            }

            Item {
                Layout.fillHeight: true
            }
        }
    }
}
