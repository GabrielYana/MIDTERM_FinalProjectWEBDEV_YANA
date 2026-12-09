var API_URL = '/api';
var token = localStorage.getItem('access_token');

function sendRequest(url, method, data, useToken) {
  var headers = { 'Content-Type': 'application/json' };
  if (useToken && token) {
    headers.Authorization = 'Bearer ' + token;
  }

  return fetch(API_URL + url, {
    method: method,
    headers: headers,
    body: data ? JSON.stringify(data) : undefined
  }).then(function(response) {
    return response.json().then(function(result) {
      if (!response.ok) {
        throw new Error(result.detail || 'Something went wrong.');
      }
      return result;
    });
  });
}

function logout() {
  localStorage.removeItem('access_token');
  token = null;
  window.location.href = 'login.html';
}

var signupForm = document.getElementById('signupForm');
if (signupForm) {
  signupForm.addEventListener('submit', function(event) {
    event.preventDefault();

    var name = document.getElementById('signupName').value.trim();
    var email = document.getElementById('signupEmail').value.trim();
    var password = document.getElementById('signupPassword').value;

    sendRequest('/auth/register', 'POST', {
      name: name,
      email: email,
      password: password
    }, false).then(function() {
      alert('Account created! You can now login.');
      window.location.href = 'login.html';
    }).catch(function(error) {
      alert(error.message);
    });
  });
}

var loginForm = document.getElementById('loginForm');
if (loginForm) {
  loginForm.addEventListener('submit', function(event) {
    event.preventDefault();

    var email = document.getElementById('loginEmail').value.trim();
    var password = document.getElementById('loginPassword').value;

    sendRequest('/auth/login', 'POST', {
      email: email,
      password: password
    }, false).then(function(result) {
      localStorage.setItem('access_token', result.access_token);
      token = result.access_token;
      window.location.href = 'feed.html';
    }).catch(function(error) {
      alert(error.message);
    });
  });
}

function formatPostDate(value) {
  return new Date(value).toLocaleString();
}

function addLikeButton(button) {
  button.addEventListener('click', function() {
    var postId = button.getAttribute('data-id');
    if (!postId) return;

    sendRequest('/posts/' + postId + '/like', 'POST', null, true)
      .then(function(result) {
        button.querySelector('span').textContent = result.likes;
      }).catch(function(error) {
        alert(error.message);
      });
  });
}

function createPostElement(data) {
  var post = document.createElement('div');
  post.className = 'post';

  var title = document.createElement('div');
  title.className = 'post-title';
  var author = document.createElement('b');
  author.textContent = data.author_name;
  title.appendChild(author);
  title.appendChild(document.createTextNode(' - ' + formatPostDate(data.created_at)));

  var body = document.createElement('div');
  body.className = 'post-body';
  body.textContent = data.content;

  var actions = document.createElement('div');
  actions.className = 'post-actions';
  var likeButton = document.createElement('button');
  likeButton.className = 'like-btn';
  likeButton.setAttribute('data-id', data.id);
  likeButton.innerHTML = 'Like (<span>' + data.likes + '</span>)';
  actions.appendChild(likeButton);

  post.appendChild(title);
  post.appendChild(body);
  post.appendChild(actions);
  addLikeButton(likeButton);
  return post;
}

function loadPosts() {
  var postsContainer = document.getElementById('posts');
  if (!postsContainer) return;

  sendRequest('/posts', 'GET', null, true).then(function(posts) {
    postsContainer.innerHTML = '';
    for (var i = 0; i < posts.length; i++) {
      postsContainer.appendChild(createPostElement(posts[i]));
    }
  }).catch(function(error) {
    alert(error.message);
    if (error.message.indexOf('token') !== -1 || error.message.indexOf('login') !== -1) {
      logout();
    }
  });
}

var postBtn = document.getElementById('postBtn');
if (postBtn) {
  postBtn.addEventListener('click', function() {
    var text = document.getElementById('postText').value.trim();
    if (text === '') {
      alert('Please type something first.');
      return;
    }

    sendRequest('/posts', 'POST', { content: text }, true).then(function(data) {
      var postsContainer = document.getElementById('posts');
      postsContainer.insertBefore(createPostElement(data), postsContainer.firstChild);
      document.getElementById('postText').value = '';
    }).catch(function(error) {
      alert(error.message);
    });
  });
}

// Feed, profile, and settings pages require a valid JWT.
var pagePath = window.location.pathname;
var protectedPage = pagePath.endsWith('/feed.html') ||
                    pagePath.endsWith('/profile.html') ||
                    pagePath.endsWith('/settings.html');

if (protectedPage) {
  if (!token) {
    window.location.href = 'login.html';
  } else {
    sendRequest('/auth/me', 'GET', null, true).then(function(user) {
      var profileName = document.getElementById('profileName');
      var profileEmail = document.getElementById('profileEmail');
      var profileRole = document.getElementById('profileRole');

      if (profileName) profileName.textContent = user.name;
      if (profileEmail) profileEmail.textContent = user.email;
      if (profileRole) profileRole.textContent = user.role;
      if (pagePath.endsWith('/feed.html')) loadPosts();
    }).catch(function() {
      localStorage.removeItem('access_token');
      window.location.href = 'login.html';
    });
  }
}

var logoutLink = document.getElementById('logoutLink');
if (logoutLink) {
  logoutLink.addEventListener('click', function(event) {
    event.preventDefault();
    logout();
  });
}
