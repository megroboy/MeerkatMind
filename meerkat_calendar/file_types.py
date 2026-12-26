from pathlib import PurePath

from django.utils.translation import gettext_lazy as _

# The original filename is kept even when storage renames a duplicate.
FILE_TYPES = {
    'image': (_('Изображения'), 'jpg jpeg jfif png webp gif bmp svg ico avif heic heif tiff tif raw psd dng'),
    'video': (_('Видео'), 'mp4 mov avi mkv wmv webm mpeg mpg m4v flv 3gp ogv mts ts vob'),
    'audio': (_('Музыка'), 'mp3 wav flac wma ogg oga opus aac m4a m4b mid midi alac aiff amr'),
    'archive': (_('Архивы'), 'zip rar 7z tar gz bz2 xz tgz zst lz lzma tbz tbz2 cab zipx'),
    'app': (_('Программы'), 'exe msi msix apk app appx dmg pkg deb rpm iso com jar bat cmd run appimage'),
    'document': (_('Документы'), 'doc docx odt txt rtf md pages epub fb2 mobi djvu'),
    'pdf': ('PDF', 'pdf'),
    'sheet': (_('Таблицы'), 'xls xlsx xlsm csv tsv ods numbers'),
    'slides': (_('Презентации'), 'ppt pptx odp key'),
    'code': (_('Код'), 'py js jsx tsx css scss html htm java c cpp cs h go rs php rb sh ps1 json xml sql yaml yml'),
    'other': (_('Другие'), ''),
}

KINDS = {ext: kind for kind, (_, extensions) in FILE_TYPES.items() for ext in extensions.split()}


def file_kind(name):
    return KINDS.get(PurePath(name).suffix[1:].lower(), 'other')
