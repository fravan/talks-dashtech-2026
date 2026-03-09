from django.shortcuts import render
from django.http import StreamingHttpResponse
from django.views.decorators.http import require_POST
from datastar_py import ServerSentEventGenerator as SSE

count = 0


def index(request):
    return render(request, 'index.html', {'count': count})


@require_POST
def increment(request):
    global count
    count += 1

    def stream():
        yield SSE.patch_elements(f'<p id="count">Current count: {count}</p>')

    return StreamingHttpResponse(stream(), content_type='text/event-stream')

