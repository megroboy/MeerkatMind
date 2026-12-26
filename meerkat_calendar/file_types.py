from pathlib import PurePath

# The original filename is kept even when storage renames a duplicate.
FILE_TYPES = {
    'image': ('Изображения', 'jpg jpeg jfif png webp gif bmp svg ico avif heic heif tiff tif raw psd dng'),
    'video': ('Видео', 'mp4 mov avi mkv wmv webm mpeg mpg m4v flv 3gp ogv mts ts vob'),
    'audio': ('Музыка', 'mp3 wav flac wma ogg oga opus aac m4a m4b mid midi alac aiff amr'),
    'archive': ('Архивы', 'zip rar 7z tar gz bz2 xz tgz zst lz lzma tbz tbz2 cab zipx'),
    'app': ('Программы', 'exe msi msix apk app appx dmg pkg deb rpm iso com jar bat cmd run appimage'),
    'document': ('Документы', 'doc docx odt txt rtf md pages epub fb2 mobi djvu'),
    'pdf': ('PDF', 'pdf'),
    'sheet': ('Таблицы', 'xls xlsx xlsm csv tsv ods numbers'),
    'slides': ('Презентации', 'ppt pptx odp key'),
    'code': ('Код', 'py js jsx tsx css scss html htm java c cpp cs h go rs php rb sh ps1 json xml sql yaml yml'),
    'other': ('Другие', ''),
}

KINDS = {ext: kind for kind, (_, extensions) in FILE_TYPES.items() for ext in extensions.split()}


def file_kind(name):
    return KINDS.get(PurePath(name).suffix[1:].lower(), 'other')
