//JS Application of the redFishBay
var redFish = redFish || {};

redFish = (function ($) {
        this.app = null;
        this.isDebugMod = false;
        this.currentUser = {is_authenticated: false};
        this.currentModalWindow = null;
        this.csrftoken = null;
        this.currentURL = '';
        this.aimURL = '';
        this.pageData = {
            pageType: '',
            textData: null,
            authorData: null,
            textPartData: null,
            authorsList: []
        };
        this.lastActionResult = {
            "error": "",
            "message": "",
            "success": true,
            "action": "",
            "data": {}
        };
        this.config = {
            "is_debug_mod": false,
            'name': 'RedFish',
            'base_title': 'RedFishBay',
            'roles_list': [],
            'epub_btn': {
                'active_for_text': true,
                'active_for_book': true
            }
        };
        this.dict = {};
        this.els = {
            mw: null
        };
        this.quillEditorOptions = {
            theme: 'snow',
            modules: {
                // htmlEditButton: {},
                toolbar: [
                    [
                        'bold',
                        'italic',
                        'underline',
                        'strike',
                        'blockquote',
                        'code-block',
                        'link',
                        'video',

                    ],
                    //[{'header': 1}, {'header': 2}],
                    [
                        {'script': 'sub'},
                        {'script': 'super'},
                        {'indent': '-1'},
                        {'indent': '+1'},
                        {'color': []},
                        {'background': []},
                        {'list': 'ordered'},
                        {'list': 'bullet'},
                        {'align': []},
                        {'header': [1, 2, 3, 4, 5, 6, false]},
                        'clean'
                    ],
                    //[{'direction': 'rtl'}],
                    //[{'size': ['small', false, 'large', 'huge']}],
                    //[{'font': []}],
                ]
            }
        };
        this.sxreenTresholds = {
            'xl': 1400,
            'l': 1200,
            'm': 992,
            's': 768,
            'xs': 576
        };
        this.modalSizeClasses = {
            'xl': 'modal-lg',
            'l': 'modal-lg',
            'm': '',
            's': 'modal-sm',
            'xs': 'modal-sm'
        };
        this.requestActor = null

        //Starting method of application
        this.startApplication = function () {
            this.buildConfig();
            this.registerComponents();
            this.buildVueApp();
            this.log("The" + this.config.name + " app started with config::" + JSON.stringify(this.config));
        };
        //Build config
        this.buildConfig = function () {
            this.buildQuillConfig()
            this.csrftoken = this.getCookie('csrftoken');
            this.currentURL = $(location).attr('href');
            this.isDebugMod = this.config.is_debug_mod;
        };
        // Build Quill config
        this.buildQuillConfig = function () {
            let block = Quill.import('blots/block');
            block.tagName = 'div';
            block.className = 'q_block';
            Quill.register(block);
        }
        //Build Vue application
        this.buildVueApp = function () {
            this.app = new Vue({
                el: '#app_container',
                data: {
                    user: redFish.currentUser,
                    lar: redFish.lastActionResult,
                    mw_content: {
                        'title': 'My modal',
                        'body': '',
                        'component_name': '',
                        'footer': ''
                    },//Default content of modal window
                    hidden_form_data: {
                        'action': '',
                        'actionLabel': redFish.t('Yes'),
                        'cancelLabel': redFish.t('No'),
                        'data': [] //Additional data for hidden form in format:[{name:'name',value:'val'}]
                    },//Two buttons form for simple actions
                    text_form_data: {
                        id: null,
                        title: '',
                        alias: '',
                        description: '',
                        keywords: '',
                        order: 0,
                        source: '',
                        created: '',
                        updated: '',
                        //relations
                        author: null,
                        books: [],
                        image: null,
                        about: ''

                    },
                    author_form_data: {
                        id: null,
                        alias: '',
                        first_name: '',
                        last_name: '',
                        middle_name: '',
                        email: '',
                        order: 0,
                        about: '',
                        description: '',
                        keywords: '',
                        created: '',
                        updated: '',
                        editor: 0,
                        //relations
                        user: null,
                        image: null,
                        books: []
                    },
                    book_form_data: {
                        id: null,
                        title: '',
                        alias: '',
                        order: '',
                        description: '',
                        keywords: '',
                        created: '',
                        updated: '',
                        editor: 0,
                        //relations
                        authors: [],
                        texts: [],
                        image: null
                    },
                    text_part_form_data: {
                        id: null,
                        title: '',
                        alias: '',
                        order: '',
                        content: '',
                        description: '',
                        keywords: '',
                        created: '',
                        updated: '',
                        stared: 0,
                        subtitle: '',
                        name: '',
                        video: '',
                        editor: 0,
                        quote: '',
                        //relations
                        text: null,
                        image: null
                    },
                    authors_list: [],
                },
            });
        };
        //Register vue components
        this.registerComponents = function () {
            Vue.use(window.VueQuillEditor)
            Vue.component('simple-message', this.SimpleMessage);
            Vue.component('hidden-input', this.HiddenInput);
            Vue.component('user-block', this.UserBlock);
            Vue.component('login-form', this.LoginForm);
            Vue.component('hidden-form', this.HiddenForm);
            Vue.component('modal-window', this.ModalWindow);
            Vue.component('text-edit-interface', this.TextEditInterface);
            Vue.component('text-edit-form', this.TextEditForm);
            Vue.component('author-edit-interface', this.AuthorEditInterface);
            Vue.component('author-edit-form', this.AuthorEditForm);
            Vue.component('book-edit-interface', this.BookEditInterface);
            Vue.component('book-edit-form', this.BookEditForm);
            Vue.component('text-list-interface', this.TextListInterface);
            Vue.component('text-part-edit-interface', this.TextPartEditInterface);
            Vue.component('text-part-edit-form', this.TextPartEditForm);
            Vue.component('search-form', this.SearchForm);
            Vue.component('image-viewer', this.imageViewer);
            Vue.component('footnote', this.Footnote);
            Vue.component('download-interface', this.DownloadInterface);
            //Vue.component('dropdown-list', Dropdown);


        };
        //User block in top navbar menu component
        this.UserBlock = {
            data: function () {
                return {
                    loginLabel: redFish.t('Login'),
                    logoutLabel: redFish.t('Logout'),
                    helloFraze: redFish.t('Hello')
                }
            },
            props: ['user', 'lar'],
            methods: {
                openLoginWindow: function (event) {
                    let co = {
                        title: redFish.t('Insert registration data:'),
                        component_name: 'login-form'
                    };
                    redFish.showInModal(co);
                },
                openLogoutDialog: function (event) {
                    redFish.aimURL = redFish.currentURL;
                    redFish.log('Logout dialog!');
                    redFish.app.$data.hidden_form_data.action = 'logout';
                    let co = {
                        title: redFish.t('Do you really want to logout?'),
                        component_name: 'hidden-form'
                    };
                    redFish.showInModal(co);
                }
            },
            mounted: function () {
                this.$nextTick(function () {
                    if (this.lar.action === 'login' && this.lar.success === false) {
                        this.openLoginWindow();
                    }
                });
            },
            template: '<div class="user-block container-fluid d-flex justify-content-end">' +
                '<template v-if="user.is_authenticated">' +
                '<span class="text-light pr-2">{{ helloFraze }} {{ user.username }}</span>' +
                '<button v-on:click="openLogoutDialog" type="button" class="btn btn-outline-light btn-sm logout-btn">{{ logoutLabel }}</button>' +
                '</template>' +
                '<template v-else>' +
                '<button v-on:click="openLoginWindow" type="button" class="btn btn-outline-light btn-sm login-btn">{{ loginLabel }}</button>' +
                '</template></div>'
            ,
        };
        //Login window
        this.LoginForm = {
            data: function () {
                return {
                    usernameLabel: redFish.t('Username or email'),
                    passwordLabel: redFish.t('Password'),
                    sendButtonLabel: redFish.t('Send'),
                    username: '',
                    password: '',
                    csrf_token: redFish.csrftoken,
                    c_url: redFish.currentURL,
                    lar: redFish.lastActionResult
                }
            },
            methods: {},
            template: '<form method="post" :action="c_url">' +
                '<simple-message v-if = "lar.action == \'login\'" v-bind:lar = "lar"></simple-message>' +
                '<div class="mb-3">' +
                '<label for="user-name" class="form-label">{{usernameLabel}}</label>' +
                '<input type="text" name="username" class="form-control" id="user-name" :value="username">' +
                '</div>' +
                '<div class="mb-3">' +
                '<label for="password" class="form-label">{{passwordLabel}}</label>' +
                '<input type="text" name="password" class="form-control" id="password" :value="password">' +
                '</div>' +
                '<input type="hidden" name="csrfmiddlewaretoken" :value="csrf_token">' +
                '<input type="hidden" name="action" value="login">' +
                '<button type="submit" class="btn btn-primary send-auth-request-btn float-right">{{ sendButtonLabel }}</button>' +
                '</form>'
        };
        //Hidden form
        this.HiddenForm = {
            data: function () {
                return {
                    csrf_token: redFish.csrftoken,
                    c_url: redFish.aimURL,
                    hidden_form_data: redFish.app.$data.hidden_form_data
                }
            },
            methods: {
                cancel_action: function () {
                    redFish.log('Hidden form will be closed!');
                    redFish.hideModal();
                }
            },
            template: '<form method="post" :action="c_url">' +
                '<input type="hidden" name="csrfmiddlewaretoken" v-bind:value="csrf_token">' +
                '<input type="hidden" name="action" v-bind:value="hidden_form_data.action">' +
                '<hidden-input v-if="hidden_form_data.data.length" v-for="item in hidden_form_data.data" v-bind:item ="item" v-bind:key ="item.name"></hidden-input>' +
                '<div role="group" class="btn-group float-right">' +
                '<button type="button" v-on:click="cancel_action" class="btn btn-secondary cancel-hidden-form-btn">{{ hidden_form_data.cancelLabel }}</button>' +
                '<button type="submit" class="btn btn-primary send-hidden-form-btn">{{ hidden_form_data.actionLabel }}</button>' +
                '</div>' +
                '</form>'

        };
        //Hidden input
        this.HiddenInput = {
            props: {
                item: Object
            },
            template: '<input type="hidden" v-bind:name="item.name" v-bind:value="item.value">'

        };
        //Simple message
        this.SimpleMessage = {
            props: ['lar'],
            template: '<div v-if="lar.message || lar.error">' +
                '<div v-if="lar.success == false" class="alert alert-danger" role="alert">{{ lar.error }}</div>' +
                '<div v-if="lar.success == true" class="alert alert-success" role="alert">{{ lar.message }}</div>' +
                '</div>'

        };

        /*
        Text editing interface
         */
        //TextEditInterface
        this.TextEditInterface = {

            data: function () {
                return {
                    lar: redFish.lastActionResult,
                    csrf_token: redFish.csrftoken,
                    c_url: redFish.aimURL,
                    synch_action: 'synchronise_text'
                }
            },
            methods: {
                getActions: function () {
                    return ['text_edit', 'text_delete'];
                },
                createMe: function () {
                    redFish.log('Create text!!!');
                    redFish.app.$data.text_form_data.author = this.author
                    redFish.app.$data.author_list = redFish.pageData.authorsList;
                    redFish.app.$data.text_form_data.type = this.type
                    redFish.log('text_form_data:: ' + JSON.stringify(redFish.app.$data.text_form_data))
                    let co = {
                        title: redFish.t('Create text'),
                        component_name: 'text-edit-form',
                    };
                    redFish.showInModal(co);
                    redFish.log('Create text!!!');
                },
                editMe: function () {
                    if (redFish.pageData.textData) {
                        redFish.app.$data.text_form_data = redFish.pageData.textData;
                    }
                    if (redFish.pageData.authorsList) {
                        redFish.app.$data.author_list = redFish.pageData.authorsList;
                    }
                    redFish.app.$data.text_form_data.author = this.author
                    redFish.app.$data.text_form_data.type = this.type
                    redFish.log('text_form_data:: ' + JSON.stringify(redFish.app.$data.text_form_data))
                    let co = {
                        title: redFish.t('Edt text'),
                        component_name: 'text-edit-form',
                    };
                    redFish.showInModal(co);
                    redFish.log('Edit text!!!');
                },
                openDeleteDialog: function () {
                    redFish.aimURL = '/texts/' + this.author.alias;
                    if (Number(this.struct)) {
                        redFish.aimURL = '/root/author/' + this.author.alias + '/';
                    }
                    redFish.log('Text delete dialog! struct::' + this.struct + ' aimURL::' + redFish.aimURL);
                    redFish.app.$data.hidden_form_data.action = 'text_delete';
                    redFish.app.$data.hidden_form_data.data = [{name: 'text_id', value: this.text.id}];
                    let co = {
                        title: redFish.t('Do you really want to delete text "%n" ?', {'%n': this.text.title}),
                        component_name: 'hidden-form'
                    };
                    redFish.showInModal(co);
                },
                setWaitingScreen: function () {
                    redFish.setWaitingScreen();
                }
            },
            mounted: function () {
                let that = this;
                this.$nextTick(function () {
                    redFish.log('Text edit interface mounted function!!! actions:: ' + JSON.stringify(this.actions));
                    if (_.indexOf(this.getActions(), String(this.lar.action)) >= 0 && this.lar.success === false) {
                        if (this.lar.action === 'text_edit') {
                            this.editMe();
                        }
                    }
                });
            },
            props: {
                user: {
                    type: Object,
                    required: true
                },
                mod: {
                    type: Number,
                    default: 1
                },
                type: {
                    type: Number,
                    default: 0
                },
                author: {
                    type: Object,
                },
                text: {
                    type: Object,
                    default: {}
                },
                struct: {
                    type: Number,
                    default: 0
                }
            },
            template: '<form class="sinh_form" method="post" :action="c_url"><div v-if="user.is_authenticated" class="input-group input-group-sm" role="group">' +
                '<div class="btn-group btn-group-sm" role="group" aria-label="First group">' +
                '<button v-if="mod==2" v-on:click="setWaitingScreen" type="submit" class="btn btn-secondary text_synchronise_btn pb-1">' +
                '<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" fill="currentColor" class="bi bi-arrow-repeat" viewBox="0 0 16 16">' +
                '<path d="M11.534 7h3.932a.25.25 0 0 1 .192.41l-1.966 2.36a.25.25 0 0 1-.384 0l-1.966-2.36a.25.25 0 0 1 .192-.41zm-11 2h3.932a.25.25 0 0 0 .192-.41L2.692 6.23a.25.25 0 0 0-.384 0L.342 8.59A.25.25 0 0 0 .534 9z"/>' +
                '<path fill-rule="evenodd" d="M8 3c-1.552 0-2.94.707-3.857 1.818a.5.5 0 1 1-.771-.636A6.002 6.002 0 0 1 13.917 7H12.9A5.002 5.002 0 0 0 8 3zM3.1 9a5.002 5.002 0 0 0 8.757 2.182.5.5 0 1 1 .771.636A6.002 6.002 0 0 1 2.083 9H3.1z"/>' +
                '</svg>' +
                '</button>' +
                '<button v-if="mod==2" v-on:click="editMe" type="button" class="btn btn-secondary text_edit_btn pb-1">' +
                '<svg xmlns="http://www.w3.org/2000/svg" width="16" height="20" fill="currentColor" class="bi bi-pen-fill" viewBox="0 0 16 16">\n' +
                '  <path d="M13.498.795l.149-.149a1.207 1.207 0 1 1 1.707 1.708l-.149.148a1.5 1.5 0 0 1-.059 2.059L4.854 14.854a.5.5 0 0 1-.233.131l-4 1a.5.5 0 0 1-.606-.606l1-4a.5.5 0 0 1 .131-.232l9.642-9.642a.5.5 0 0 0-.642.056L6.854 4.854a.5.5 0 1 1-.708-.708L9.44.854A1.5 1.5 0 0 1 11.5.796a1.5 1.5 0 0 1 1.998-.001z"/>\n' +
                '</svg>' +
                '</button>' +
                '<button v-if="mod==1" v-on:click="createMe" type="button" class="btn btn-secondary text_create_btn">' +
                '<svg xmlns="http://www.w3.org/2000/svg" width="16" height="20" fill="currentColor" class="bi bi-plus-lg" viewBox="0 0 16 16">' +
                '<path d="M8 0a1 1 0 0 1 1 1v6h6a1 1 0 1 1 0 2H9v6a1 1 0 1 1-2 0V9H1a1 1 0 0 1 0-2h6V1a1 1 0 0 1 1-1z"/>' +
                '</svg>' +
                '</button>' +
                '<button v-if="mod==2"  v-on:click="openDeleteDialog" type="button" class="btn btn-danger text_delete_btn">' +
                '<svg xmlns="http://www.w3.org/2000/svg" width="16" height="20" fill="currentColor" class="bi bi-x" viewBox="0 0 16 16">\n' +
                '  <path d="M4.646 4.646a.5.5 0 0 1 .708 0L8 7.293l2.646-2.647a.5.5 0 0 1 .708.708L8.707 8l2.647 2.646a.5.5 0 0 1-.708.708L8 8.707l-2.646 2.647a.5.5 0 0 1-.708-.708L7.293 8 4.646 5.354a.5.5 0 0 1 0-.708z"/>\n' +
                '</svg>' +
                '</button>' +
                '</div>' +
                '</div>' +
                '<input type="hidden" name="csrfmiddlewaretoken" v-bind:value="csrf_token">' +
                '<input type="hidden" name="action" v-bind:value="synch_action">' +
                '<input type="hidden" name="text_id" v-bind:value="text.id">' +
                '</form>'
        };
        //Text edit form
        this.TextEditForm = {
            data: function () {
                return {
                    //Language vars roleLabel
                    titleLabel: redFish.t('Title'),
                    aliasLabel: redFish.t('Alias'),
                    aboutLabel: redFish.t('About'),
                    roleLabel: redFish.t('Role'),
                    deleteImageLabel: redFish.t('Delete'),
                    authorLabel: redFish.t('Author'),
                    typeLabel: redFish.t('Type'),
                    idLabel: redFish.t('ID'),
                    descriptionLabel: redFish.t('Description'),
                    keywordsLabel: redFish.t('Keywords'),
                    sendButtonLabel: redFish.t('Send'),
                    orderLabel: redFish.t('Order'),
                    sourceLabel: redFish.t('Source'),
                    imageFileLabel: redFish.t('Cover'),
                    inProgressLabel: redFish.t('in progress'),
                    //Request vars imageFileLabel
                    pd: redFish.app.$data.text_form_data,
                    al: redFish.app.$data.author_list,
                    csrf_token: redFish.csrftoken,
                    c_url: redFish.currentURL,
                    lar: redFish.lastActionResult,
                    roles_array: redFish.config.roles_list,
                }
            },
            mounted: function () {
                redFish.log('Authors list' + JSON.stringify(this.al));
            },
            methods: {
                choseAuthor: function (e) {
                    let but = $(e.target);
                    let aid = but.data('aid');
                    let an = but.text();
                    redFish.log('Authors name: ' + an + ' author id: ' + aid);
                    this.pd.author.id = Number(aid);
                    this.pd.author.full_name = an;

                }
            },
            computed: {
                imageLink: function () {
                    if (_.has(this.pd, 'image_link')) {
                        return this.pd.image_link;
                    } else {
                        return '';
                    }
                }
            },
            props: {},
            template: '<form method="post" :action="c_url" enctype="multipart/form-data">' +
                '<simple-message v-if = "lar.action == \'text_edit\'" v-bind:lar = "lar"></simple-message>' +
                '<div class="mb-3">' +
                '<div class="dropdown">' +
                '{{ authorLabel }} : <button class="btn btn-secondary dropdown-toggle" type="button" id="authorDropDown" data-bs-toggle="dropdown" aria-expanded="false">' +
                '{{ pd.author.full_name }}</button> | {{ typeLabel }} : {{ pd.type }}' +
                '<ul class="dropdown-menu" aria-labelledby="authorDropDown">' +
                '<li v-for="au in al" :key="au.id"><button v-on:click="choseAuthor" :data-aid="au.id" class="dropdown-item">{{ au.last_name }} {{ au.first_name }}</button></li>' +
                '</ul>' +
                '<input type="hidden" name="author" id="author-field" :value="pd.author.id">' +
                '</div>' +
                '</div>' +
                '<div class="input-group mb-3">' +
                '<div class="input-group-text">{{ idLabel }}:{{ pd.id }} | {{ aliasLabel }}</div>' +
                '<input type="text" name="alias" class="form-control" id="alias-str" v-model="pd.alias">' +
                '</div>' +
                '<div class="input-group mb-3">' +
                '<div class="input-group-text">{{ orderLabel }}</div>' +
                '<input type="number" name="order" class="form-control" id="order-str" v-model="pd.order">' +
                '<div class="input-group-text">' +
                '<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" fill="currentColor" class="bi bi-pen-fill" viewBox="0 0 16 16">\n' +
                '  <path d="m13.498.795.149-.149a1.207 1.207 0 1 1 1.707 1.708l-.149.148a1.5 1.5 0 0 1-.059 2.059L4.854 14.854a.5.5 0 0 1-.233.131l-4 1a.5.5 0 0 1-.606-.606l1-4a.5.5 0 0 1 .131-.232l9.642-9.642a.5.5 0 0 0-.642.056L6.854 4.854a.5.5 0 1 1-.708-.708L9.44.854A1.5 1.5 0 0 1 11.5.796a1.5 1.5 0 0 1 1.998-.001z"/>\n' +
                '</svg>' +
                '</div>' +
                '<input type="checkbox" name="in_progress" class="form-control" id="in_progress-checkbox" true-value="1" false-value="0" v-model="pd.in_progress" :value="pd.in_progress">' +
                '<div class="input-group-text">' +
                '<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" fill="currentColor" class="bi bi-star-fill" viewBox="0 0 16 16">\n' +
                '  <path d="M3.612 15.443c-.386.198-.824-.149-.746-.592l.83-4.73L.173 6.765c-.329-.314-.158-.888.283-.95l4.898-.696L7.538.792c.197-.39.73-.39.927 0l2.184 4.327 4.898.696c.441.062.612.636.282.95l-3.522 3.356.83 4.73c.078.443-.36.79-.746.592L8 13.187l-4.389 2.256z"/>\n' +
                '</svg>' +
                '</div>' +
                '<input type="checkbox" name="stared" class="form-control" id="stared-checkbox" true-value="1" false-value="0" v-model="pd.stared" :value="pd.stared">' +
                '</div>' +
                '<div class="input-group mb-3">' +
                '<div class="input-group-text">{{ roleLabel }}</div>' +
                '<select name="role" class="form-select" v-model="pd.role">' +
                '<option v-for="role in roles_array" v-bind:value="role.val">{{ role.key }}' +
                '</option>' +
                '</select>' +
                '</div>' +
                '<div class="input-group mb-3">' +
                '<div class="input-group-text">{{ titleLabel }}</div>' +
                '<input type="text" name="title" class="form-control" id="title-str" v-model="pd.title">' +
                '</div>' +
                '<div class="input-group mb-3">' +
                '<div class="input-group-text">' +
                '<span>{{ sourceLabel }}</span>&nbsp;&nbsp;<input class="check_input pl-2" name="update_from_source" type="checkbox" value="1">' +
                '</div>' +
                '<input type="text" name="source" class="form-control" id="source-str" v-model="pd.source">' +
                '</div>' +
                '<div class="row form-image-area pt-3 pb-3 mt-3 mb-3 mr-1 ml-1">' +
                '<div v-if="imageLink" class="col-sm-4 pr-0">' +
                '<img :src="imageLink" class="card-img-top" alt="...">' +
                '</div>' +
                '<div class="col-sm-8">' +
                '<div class="input-group mt-2">' +
                '<div class="input-group-text">{{ imageFileLabel }}</div>' +
                '<input class="form-control" name="image" type="file">' +
                '</div>' +
                '<div v-if="imageLink" class="input-group mt-4">' +
                '<div class="input-group-text">{{ deleteImageLabel }}</div>' +
                '<input type="checkbox" name="is_need_to_delete_image" class="form-control" id="is_need_to_delete_image-checkbox" true-value="1" false-value="0">' +
                '</div>' +
                '</div>' +
                '</div>' +
                '<div class="input-group mb-3">' +
                '<div class="input-group-text">{{aboutLabel}}</div>' +
                '<textarea name="about" class="form-control" v-model="pd.about" id="about_area" rows="5"></textarea>' +
                '</div>' +
                '<div class="input-group mb-3">' +
                '<div class="input-group-text">{{descriptionLabel}}</div>' +
                '<textarea name="description" class="form-control" v-model="pd.description" id="description_area" rows="3"></textarea>' +
                '</div>' +
                '<div class="input-group mb-3">' +
                '<div class="input-group-text">{{ keywordsLabel }}</div>' +
                '<input type="text" name="keywords" class="form-control" id="keywords-str" v-model="pd.keywords">' +
                '</div>' +
                '<input type="hidden" name="csrfmiddlewaretoken" :value="csrf_token">' +
                '<input type="hidden" name="id" :value="pd.id">' +
                '<input type="hidden" name="type" :value="pd.type">' +
                '<input type="hidden" name="action" value="text_edit">' +
                '<button type="submit" class="btn btn-primary send-auth-request-btn float-right">{{ sendButtonLabel }}</button>' +
                '</form>'
        };
        /*
        Text part editing interface
         */
        //TextEditInterface
        this.TextPartEditInterface = {

            data: function () {
                return {
                    lar: redFish.lastActionResult,
                    csrf_token: redFish.csrftoken,
                    c_url: redFish.aimURL,
                }
            },
            methods: {
                getActions: function () {
                    return ['text-part_edit', 'text_part_delete'];
                },
                createMe: function () {
                    //redFish.app.$data.text_form_data.author = this.author
                    redFish.app.$data.text_part_form_data.text = this.text
                    let co = {
                        title: redFish.t('Create text'),
                        component_name: 'text-part-edit-form',
                    };
                    redFish.showInModal(co);
                    redFish.log('Create text part!!!');
                },
                editMe: function () {
                    if (redFish.pageData.textPartData) {
                        redFish.app.$data.text_part_form_data = redFish.pageData.textPartData;
                    }
                    //redFish.app.$data.text_form_data.author = this.author
                    //redFish.log('Current author:: ' + JSON.stringify(this.author))
                    let co = {
                        title: redFish.t('Edt text part'),
                        component_name: 'text-part-edit-form',
                    };
                    redFish.showInModal(co);
                    redFish.log('Edit text part!!!');
                },
                openDeleteDialog: function () {
                    redFish.aimURL = '/text/' + this.text.alias + '/';
                    if (Number(this.struct)) {
                        //redFish.aimURL = '/root/list/' + redFish.pageData.authorData.alias + '/' + this.text.alias + '/';
                        redFish.aimURL = '/root/author/' + redFish.pageData.authorData.alias + '/';
                    }
                    redFish.log('Text delete dialog! isStructure::' + this.struct + ' aimURL::' + redFish.aimURL);
                    redFish.app.$data.hidden_form_data.action = 'text_part_delete';
                    redFish.app.$data.hidden_form_data.data = [{name: 'text_part_id', value: this.part.id}];
                    let co = {
                        title: redFish.t('Do you really want to delete text part "%n" ?', {'%n': this.part.title}),
                        component_name: 'hidden-form'
                    };
                    redFish.showInModal(co);
                },
                setWaitingScreen: function () {
                    redFish.setWaitingScreen();
                }
            },
            mounted: function () {
                let that = this;
                this.$nextTick(function () {
                    redFish.log('Text edit interface mounted function!!! actions:: ' + JSON.stringify(this.actions));
                    if (_.indexOf(this.getActions(), String(this.lar.action)) >= 0 && this.lar.success === false) {
                        if (this.lar.action === 'text_edit') {
                            this.editMe();
                        }
                    }
                });
            },
            props: {
                user: {
                    type: Object,
                    required: true
                },
                mod: {
                    type: Number,
                    default: 1
                },
                text: {
                    type: Object,
                },
                part: {
                    type: Object,
                    default: {}
                },
                struct: {
                    type: Number,
                    default: 0
                }
            },
            template: '<form class="sinh_form" method="post" :action="c_url"><div v-if="user.is_authenticated" class="input-group input-group-sm" role="group">' +
                '<div class="btn-group btn-group-sm" role="group" aria-label="First group">' +
                '<button v-if="mod==2" v-on:click="editMe" type="button" class="btn btn-secondary text_edit_btn pb-1">' +
                '<svg xmlns="http://www.w3.org/2000/svg" width="16" height="20" fill="currentColor" class="bi bi-pen-fill" viewBox="0 0 16 16">\n' +
                '  <path d="M13.498.795l.149-.149a1.207 1.207 0 1 1 1.707 1.708l-.149.148a1.5 1.5 0 0 1-.059 2.059L4.854 14.854a.5.5 0 0 1-.233.131l-4 1a.5.5 0 0 1-.606-.606l1-4a.5.5 0 0 1 .131-.232l9.642-9.642a.5.5 0 0 0-.642.056L6.854 4.854a.5.5 0 1 1-.708-.708L9.44.854A1.5 1.5 0 0 1 11.5.796a1.5 1.5 0 0 1 1.998-.001z"/>\n' +
                '</svg>' +
                '</button>' +
                '<button v-if="mod==1" v-on:click="createMe" type="button" class="btn btn-secondary text_create_btn">' +
                '<svg xmlns="http://www.w3.org/2000/svg" width="16" height="20" fill="currentColor" class="bi bi-plus-lg" viewBox="0 0 16 16">' +
                '<path d="M8 0a1 1 0 0 1 1 1v6h6a1 1 0 1 1 0 2H9v6a1 1 0 1 1-2 0V9H1a1 1 0 0 1 0-2h6V1a1 1 0 0 1 1-1z"/>' +
                '</svg>' +
                '</button>' +
                '<button v-if="mod==2"  v-on:click="openDeleteDialog" type="button" class="btn btn-danger text_delete_btn">' +
                '<svg xmlns="http://www.w3.org/2000/svg" width="16" height="20" fill="currentColor" class="bi bi-x" viewBox="0 0 16 16">\n' +
                '  <path d="M4.646 4.646a.5.5 0 0 1 .708 0L8 7.293l2.646-2.647a.5.5 0 0 1 .708.708L8.707 8l2.647 2.646a.5.5 0 0 1-.708.708L8 8.707l-2.646 2.647a.5.5 0 0 1-.708-.708L7.293 8 4.646 5.354a.5.5 0 0 1 0-.708z"/>\n' +
                '</svg>' +
                '</button>' +
                '</div>' +
                '</div>' +
                '</form>'
        };
        //Text edit form
        this.TextPartEditForm = {
            data: function () {
                return {
                    //Language vars quoteLabel
                    titleLabel: redFish.t('Title'),
                    editorLabel: redFish.t('HTML'),
                    quoteLabel: redFish.t('Quote'),
                    subtitleLabel: redFish.t('Subtitle'),
                    deleteImageLabel: redFish.t('Delete'),
                    nameLabel: redFish.t('Name'),
                    videoLabel: redFish.t('Video'),
                    aliasLabel: redFish.t('Alias'),
                    idLabel: redFish.t('ID'),
                    descriptionLabel: redFish.t('Description'),
                    keywordsLabel: redFish.t('Keywords'),
                    sendButtonLabel: redFish.t('Send'),
                    orderLabel: redFish.t('Order'),
                    sourceLabel: redFish.t('Source'),
                    imageFileLabel: redFish.t('Picture'),
                    contentLabel: redFish.t('Content'),
                    //Request vars imageFileLabel
                    pd: redFish.app.$data.text_part_form_data,
                    csrf_token: redFish.csrftoken,
                    c_url: redFish.currentURL,
                    lar: redFish.lastActionResult,
                    //Wysiwyg Editor
                    editorOption: redFish.quillEditorOptions
                }
            },
            methods: {},
            computed: {
                imageLink: function () {
                    if (_.has(this.pd, 'image_link')) {
                        return this.pd.image_link;
                    } else {
                        return '';
                    }
                }
            },
            props: {},
            template: '<form method="post" :action="c_url" enctype="multipart/form-data">' +
                '<simple-message v-if = "lar.action == \'text_part_edit\'" v-bind:lar = "lar"></simple-message>' +
                '<div class="input-group mb-3">' +
                '<div class="input-group-text">{{ orderLabel }}</div>' +
                '<input type="number" name="order" class="form-control" id="order-str" v-model="pd.order">' +
                '</div>' +
                '<div class="input-group mb-3">' +
                '<div class="input-group-text">{{ titleLabel }}</div>' +
                '<input type="text" name="title" class="form-control" id="title-str" v-model="pd.title">' +
                '<div class="input-group-text">' +
                '<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" fill="currentColor" class="bi bi-star-fill" viewBox="0 0 16 16">\n' +
                '  <path d="M3.612 15.443c-.386.198-.824-.149-.746-.592l.83-4.73L.173 6.765c-.329-.314-.158-.888.283-.95l4.898-.696L7.538.792c.197-.39.73-.39.927 0l2.184 4.327 4.898.696c.441.062.612.636.282.95l-3.522 3.356.83 4.73c.078.443-.36.79-.746.592L8 13.187l-4.389 2.256z"/>\n' +
                '</svg>' +
                '</div>' +
                '<input type="checkbox" name="stared" class="form-control" id="stared-checkbox" true-value="1" false-value="0" v-model="pd.stared" :value="pd.stared">' +
                '</div>' +
                '<div class="input-group mb-3">' +
                '<div class="input-group-text">{{ subtitleLabel }}</div>' +
                '<input type="text" name="subtitle" class="form-control" id="subtitle-str" v-model="pd.subtitle">' +
                '</div>' +
                '<div class="input-group mb-3">' +
                '<div class="input-group-text">{{ nameLabel }}</div>' +
                '<input type="text" name="name" class="form-control" id="name-str" v-model="pd.name">' +
                '</div>' +
                '<div class="input-group mb-3">' +
                '<div class="input-group-text">{{ videoLabel }}</div>' +
                '<input type="text" name="video" class="form-control" id="name-str" v-model="pd.video">' +
                '</div>' +
                '<div class="row form-image-area pt-3 pb-3 mt-3 mb-3 mr-1 ml-1">' +
                '<div v-if="imageLink" class="col-sm-4 pr-0">' +
                '<img :src="imageLink" class="card-img-top" alt="...">' +
                '</div>' +
                '<div class="col-sm-8">' +
                '<div class="input-group mt-2">' +
                '<div class="input-group-text">{{ imageFileLabel }}</div>' +
                '<input class="form-control" name="image" type="file">' +
                '</div>' +
                '<div v-if="imageLink" class="input-group mt-4">' +
                '<div class="input-group-text">{{ deleteImageLabel }}</div>' +
                '<input type="checkbox" name="is_need_to_delete_image" class="form-control" id="is_need_to_delete_image-checkbox" true-value="1" false-value="0">' +
                '</div>' +
                '</div>' +
                '</div>' +
                '<div class="input-group mb-3">' +
                '<div class="input-group-text">{{ editorLabel }}</div>' +
                '<input type="checkbox" name="editor" class="form-control" id="stared-checkbox" true-value="1" false-value="0" v-model="pd.editor" :value="pd.editor">' +
                '</div>' +
                '<div class="mb-3">' +
                '<quill-editor v-if = "!pd.editor || pd.editor==0" ref="myQuillEditor" v-model="pd.content" :options="editorOption" />' +
                '<textarea v-if = "pd.editor==1" name="content" class="form-control" id="content_area" v-model="pd.content" rows="10"></textarea>' +
                '</div>' +
                '<div class="input-group mb-3">' +
                '<div class="input-group-text">{{quoteLabel}}</div>' +
                '<textarea name="quote" class="form-control" id="quote_area" v-model="pd.quote" rows="5"></textarea>' +
                '</div>' +
                '<div class="input-group mb-3">' +
                '<div class="input-group-text">{{descriptionLabel}}</div>' +
                '<textarea name="description" class="form-control" id="description_area" v-model="pd.description" rows="3"></textarea>' +
                '</div>' +
                '<div class="input-group mb-3">' +
                '<div class="input-group-text">{{ keywordsLabel }}</div>' +
                '<input type="text" name="keywords" class="form-control" id="keywords-str" v-model="pd.keywords">' +
                '</div>' +
                '<input type="hidden" name="content" :value="pd.content">' +
                '<input type="hidden" name="text" :value="pd.text.id">' +
                '<input type="hidden" name="csrfmiddlewaretoken" :value="csrf_token">' +
                '<input type="hidden" name="id" :value="pd.id">' +
                '<input type="hidden" name="action" value="text_part_edit">' +
                '<button type="submit" class="btn btn-primary send-auth-request-btn float-right">{{ sendButtonLabel }}</button>' +
                '</form>'
        };

        /*
        Author editing interface
         */
        //AuthorEditInterface
        this.AuthorEditInterface = {

            data: function () {
                return {
                    lar: redFish.lastActionResult
                }
            },
            methods: {
                getActions: function () {
                    return ['author_edit', 'author_delete'];
                },
                createMe: function () {
                    redFish.app.$data.author_form_data.user = this.user;
                    redFish.app.$data.author_form_data.type = Number(this.type);
                    let co = {
                        title: redFish.t('Create author'),
                        component_name: 'author-edit-form',
                    };
                    redFish.showInModal(co);
                    redFish.log('Create author!!!');
                },
                editMe: function () {
                    if (redFish.pageData.authorData) {
                        redFish.app.$data.author_form_data = redFish.pageData.authorData;
                    }
                    redFish.app.$data.author_form_data.user = this.user;
                    let co = {
                        title: redFish.t('Edt author'),
                        component_name: 'author-edit-form',
                    };
                    redFish.showInModal(co);
                    redFish.log('Edit author!!!');
                },
                openDeleteDialog: function () {
                    redFish.log('Author delete dialog!');
                    redFish.aimURL = '/authors';
                    redFish.app.$data.hidden_form_data.action = 'author_delete';
                    redFish.app.$data.hidden_form_data.data = [{name: 'author_id', value: this.author.id}]
                    let co = {
                        title: redFish.t('Do you really want to delete author - %n ?', {'%n': this.author.full_name}),
                        component_name: 'hidden-form'
                    };
                    redFish.showInModal(co);
                },
            },
            mounted: function () {
                let that = this;
                this.$nextTick(function () {
                    redFish.log('Аuthor edit interface mounted function!!! actions:: ' + JSON.stringify(this.lar.actions));
                    if (_.indexOf(this.getActions(), String(this.lar.action)) >= 0 && this.lar.success === false) {
                        if (this.lar.action === 'author_edit') {
                            this.editMe();
                        }
                    }
                });
            },
            props: {
                user: {
                    type: Object,
                    required: true
                },
                mod: {
                    type: Number,
                    default: 1
                },
                author: {
                    type: Object,
                    default() {
                        return {};
                    }
                },
                type: {
                    type: Number,
                    default: 0
                }
            },
            template: '<form><div v-if="user.is_authenticated" class="input-group input-group-sm" role="group">' +
                '<div class="btn-group btn-group-sm" role="group" aria-label="First group">' +
                '<button v-if="mod==2" v-on:click="editMe" type="button" class="btn btn-secondary author_edit_btn">' +
                '<svg xmlns="http://www.w3.org/2000/svg" width="16" height="20" fill="currentColor" class="bi bi-pen-fill" viewBox="0 0 16 16">\n' +
                '  <path d="M13.498.795l.149-.149a1.207 1.207 0 1 1 1.707 1.708l-.149.148a1.5 1.5 0 0 1-.059 2.059L4.854 14.854a.5.5 0 0 1-.233.131l-4 1a.5.5 0 0 1-.606-.606l1-4a.5.5 0 0 1 .131-.232l9.642-9.642a.5.5 0 0 0-.642.056L6.854 4.854a.5.5 0 1 1-.708-.708L9.44.854A1.5 1.5 0 0 1 11.5.796a1.5 1.5 0 0 1 1.998-.001z"/>\n' +
                '</svg>' +
                '</button>' +
                '<button v-if="mod==1" v-on:click="createMe" type="button" class="btn btn-secondary author_create_btn">' +
                '<svg xmlns="http://www.w3.org/2000/svg" width="16" height="20" fill="currentColor" class="bi bi-plus-lg" viewBox="0 0 16 16">' +
                '<path d="M8 0a1 1 0 0 1 1 1v6h6a1 1 0 1 1 0 2H9v6a1 1 0 1 1-2 0V9H1a1 1 0 0 1 0-2h6V1a1 1 0 0 1 1-1z"/>' +
                '</svg>' +
                '</button>' +
                '<button v-if="mod==2"  v-on:click="openDeleteDialog" type="button" class="btn btn-danger author_delete_btn">' +
                '<svg xmlns="http://www.w3.org/2000/svg" width="16" height="20" fill="currentColor" class="bi bi-x" viewBox="0 0 16 16">\n' +
                '  <path d="M4.646 4.646a.5.5 0 0 1 .708 0L8 7.293l2.646-2.647a.5.5 0 0 1 .708.708L8.707 8l2.647 2.646a.5.5 0 0 1-.708.708L8 8.707l-2.646 2.647a.5.5 0 0 1-.708-.708L7.293 8 4.646 5.354a.5.5 0 0 1 0-.708z"/>\n' +
                '</svg>' +
                '</button>' +
                '</div>' +
                '</div></form>'
        };
        //Author edit form
        this.AuthorEditForm = {
            data: function () {
                return {
                    //Language vars
                    idLabel: redFish.t('ID'),
                    aliasLabel: redFish.t('Alias'),
                    deleteImageLabel: redFish.t('Delete'),
                    editorLabel: redFish.t('HTML'),
                    userToAuthorLabel: redFish.t('User of author'),
                    typeLabel: redFish.t('Type'),
                    firstNameLabel: redFish.t('First name'),
                    middleNameLabel: redFish.t('Middle name'),
                    lastNameLabel: redFish.t('Last name'),
                    descriptionLabel: redFish.t('Description'),
                    keywordsLabel: redFish.t('Keywords'),
                    orderLabel: redFish.t('Order'),
                    emailLabel: redFish.t('Email'),
                    imageFileLabel: redFish.t('Photo'),
                    aboutLabel: redFish.t('About'),
                    sendButtonLabel: redFish.t('Send'),
                    //Request vars
                    user: redFish.currentUser,
                    pd: redFish.app.$data.author_form_data,
                    csrf_token: redFish.csrftoken,
                    c_url: redFish.currentURL,
                    lar: redFish.lastActionResult,
                    //Wysiwyg Editor
                    editorOption: redFish.quillEditorOptions
                }
            },
            methods: {},
            computed: {
                imageLink: function () {
                    if (_.has(this.pd, 'image_link')) {
                        return this.pd.image_link;
                    } else {
                        return '';
                    }
                }
            },
            props: {},
            template: '<form method="post" :action="c_url" enctype="multipart/form-data">' +
                '<simple-message v-if = "lar.action == \'author_edit\'" v-bind:lar = "lar"></simple-message>' +
                '<div class="mb-3">' +
                '<div>{{ typeLabel }} : {{ pd.type }} | {{ userToAuthorLabel }} : {{ user.username }}</div>' +
                '<input type="hidden" name="user" id="user-field" v-model="user.id">' +
                '</div>' +
                '<div class="input-group mb-3">' +
                '<div class="input-group-text">{{ idLabel }}:{{ pd.id }} | {{ aliasLabel }}</div>' +
                '<input type="text" name="alias" class="form-control" id="alias-str" v-model="pd.alias">' +
                '</div>' +
                '<div class="input-group mb-3">' +
                '<div class="input-group-text">{{ firstNameLabel }}</div>' +
                '<input type="text" name="first_name" class="form-control" id="first_name-str" v-model="pd.first_name">' +
                '</div>' +
                '<div class="input-group mb-3">' +
                '<div class="input-group-text">{{ middleNameLabel }}</div>' +
                '<input type="text" name="middle_name" class="form-control" id="middle_name-str" v-model="pd.middle_name">' +
                '</div>' +
                '<div class="input-group mb-3">' +
                '<div class="input-group-text">{{ lastNameLabel }}</div>' +
                '<input type="text" name="last_name" class="form-control" id="last_name-str" v-model="pd.last_name">' +
                '</div>' +
                '<div class="input-group mb-3">' +
                '<div class="input-group-text">{{ emailLabel }}</div>' +
                '<input type="email" name="email" class="form-control" id="email-str" v-model="pd.email">' +
                '</div>' +
                '<div class="input-group mb-3">' +
                '<div class="input-group-text">{{ editorLabel }}</div>' +
                '<input type="checkbox" name="editor" class="form-control" id="stared-checkbox" true-value="1" false-value="0" v-model="pd.editor" :value="pd.editor">' +
                '</div>' +
                '<div class="mb-3">' +
                '<quill-editor v-if = "!pd.editor || pd.editor==0" ref="myQuillEditor" v-model="pd.about" :options="editorOption" />' +
                '<textarea v-if = "pd.editor==1" name="about" class="form-control" id="about_area" v-model="pd.about" rows="10"></textarea>' +
                '</div>' +
                '<div class="input-group mb-3">' +
                '<div class="input-group-text">{{ orderLabel }}</div>' +
                '<input type="number" name="order" class="form-control" id="order-str" v-model="pd.order">' +
                '</div>' +
                '<div class="row form-image-area pt-3 pb-3 mt-3 mb-3 mr-1 ml-1">' +
                '<div v-if="imageLink" class="col-sm-4 pr-0">' +
                '<img :src="imageLink" class="card-img-top" alt="...">' +
                '</div>' +
                '<div class="col-sm-8">' +
                '<div class="input-group mt-2">' +
                '<div class="input-group-text">{{ imageFileLabel }}</div>' +
                '<input class="form-control" name="image" type="file">' +
                '</div>' +
                '<div v-if="imageLink" class="input-group mt-4">' +
                '<div class="input-group-text">{{ deleteImageLabel }}</div>' +
                '<input type="checkbox" name="is_need_to_delete_image" class="form-control" id="is_need_to_delete_image-checkbox" true-value="1" false-value="0">' +
                '</div>' +
                '</div>' +
                '</div>' +
                '<div class="input-group mb-3">' +
                '<div class="input-group-text">{{descriptionLabel}}</div>' +
                '<textarea name="description" class="form-control" id="description_area" v-model="pd.description" rows="3"></textarea>' +
                '</div>' +
                '<div class="input-group mb-3">' +
                '<div class="input-group-text">{{ keywordsLabel }}</div>' +
                '<input type="text" name="keywords" class="form-control" id="keywords-str" v-model="pd.keywords">' +
                '</div>' +
                '<input type="hidden" name="about" :value="pd.about">' +
                '<input type="hidden" name="type" :value="pd.type">' +
                '<input type="hidden" name="csrfmiddlewaretoken" :value="csrf_token">' +
                '<input type="hidden" name="id" :value="pd.id">' +
                '<input type="hidden" name="action" value="author_edit">' +
                '<button type="submit" class="btn btn-primary send-auth-request-btn float-right">{{ sendButtonLabel }}</button>' +
                '</form>'
        };

        //Modal window
        this.ModalWindow = {
            data: function () {
                return {}
            },
            methods: {
                getModalSizeClass: function () {
                    let result = '';
                    let ss = redFish.getScreenSize();
                    let msa = redFish.modalSizeClasses;
                    if (_.has(msa, ss)) {
                        result = msa[ss];
                    }
                    return result;
                }
            },
            mounted: function () {
                redFish.els.mw = this.$el;
                redFish.currentModalWindow = new bootstrap.Modal(redFish.els.mw);
            },
            computed: {
                modal_dialog_class: function () {
                    let str = 'modal-dialog modal-dialog-centered'
                    let sc = this.getModalSizeClass();
                    if (sc) {
                        str += ' ' + sc;
                    }
                    return str;
                }
            },
            props: {
                mw_content: Object,
            },
            template: '<div class="modal fade" id="modal_window" data-bs-backdrop="static" data-bs-keyboard="false" tabindex="-1" aria-labelledby="modal_window_label" aria-hidden="true">' +
                '<div v-if="mw_content" :class="modal_dialog_class">' +
                '<div class="modal-content">' +
                '<div v-if="mw_content.title" class="modal-header">' +
                '<h5 class="modal-title" id="modal_window_label">{{mw_content.title}}</h5>' +
                '<button type="button" class="btn btn-light float-right" data-bs-dismiss="modal">' +
                '<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" fill="currentColor" class="bi bi-x" viewBox="0 0 16 16">' +
                '<path d="M4.646 4.646a.5.5 0 0 1 .708 0L8 7.293l2.646-2.647a.5.5 0 0 1 .708.708L8.707 8l2.647 2.646a.5.5 0 0 1-.708.708L8 8.707l-2.646 2.647a.5.5 0 0 1-.708-.708L7.293 8 4.646 5.354a.5.5 0 0 1 0-.708z"/>' +
                '</svg>' +
                '</button>' +
                '</div>' +
                '<div class="modal-body">' +
                '<component v-if="mw_content.component_name" v-bind:is="mw_content.component_name"></component>' +
                '<div v-if="mw_content.body" v-html="mw_content.body">' +
                '</div>' +
                '</div>' +
                '<div class="modal-footer" v-if="mw_content.footer" v-html="mw_content.footer" ></div>' +
                '</div>' +
                '</div>' +
                '<div v-if="!mw_content" class="d-flex spinner-container align-content-center justify-content-center" role="status">' +
                '<div class="waite-screen_spinner spinner-border text-light"  role="status">' +
                '</div>' +
                '</div>' +
                '</div>'
        };

        // Image viewer
        this.imageViewer = {
            data: function () {
                return {}
            },
            computed: {
                imageLink: function () {
                    return this.imageFolderPath + this.image.image;
                },
                full_image_class: function () {
                    if (!Number(this.adaptive)) {
                        return this.image_class;
                    }
                    let s = redFish.getScreenSize();
                    return this.image_class + ' img_' + s;
                },
            },
            methods: {
                imageClicked: function () {
                    redFish.log('image clicked!!!');
                    let co = {
                        title: this.image.title,
                        component_name: '',
                        body: this.buildImageInModal()
                    };
                    redFish.showInModal(co);
                },
                buildImageInModal: function () {
                    let str = '';
                    str += '<div class="card">';
                    if (this.imageLink) {
                        str += '<img class="card-img-top" src=' + this.imageLink + ' />';
                    }
                    str += '<div class="card-body">';
                    if (this.type === 0) {
                        str += this.buildGalleryImageDescription()
                    } else if (this.type === 1) {
                        str += this.buildTextPartImageDescription()
                    }
                    str += '</div>';
                    str += '</div>';
                    return str;
                },
                buildTextPartImageDescription() {
                    let str = '';
                    if (!this.owner) {
                        return str;
                    }
                    if (this.owner.subtitle) {
                        str += '<div class="lead">' + this.owner.subtitle + '</div>';
                    }
                    if (this.owner.name) {
                        str += '<div class="display-6">' + this.owner.name + '</div>';
                    }
                    if (this.owner.quote) {
                        str += '<div class="small">' + this.owner.quote + '</div>';
                    }
                    return str;
                },
                buildGalleryImageDescription: function () {
                    let str = '';
                    if (!this.owner) {
                        return str;
                    }
                    if (this.owner.title) {
                        str += '<h5>' + this.owner.title + '</h5>';
                    }
                    if (this.owner.subtitle) {
                        str += '<div class="lead">' + this.owner.subtitle + '</div>';
                    }
                    if (this.owner.name) {
                        str += '<div class="display-6">' + this.owner.name + '</div>';
                    }
                    if (this.owner.quote) {
                        str += '<div class="small">' + this.owner.quote + '</div>';
                    } else if (this.owner.content) {
                        str += '<div class="small">' + this.owner.content + '</div>';
                    }
                    return str;
                }
            },
            props: {
                image: {
                    type: Object,
                    default: function () {
                        return null;
                    }
                },
                type: {
                    type: Number,
                    default: 0,
                },
                adaptive: {
                    type: Number,
                    default: 0,
                },
                imageFolderPath: {
                    type: String,
                    default: '/media/'
                },
                image_class: {
                    type: String,
                    default: function () {
                        return 'img-thumbnail structure-img-thumb extendable';
                    }
                },
                div_class: {
                    type: String,
                    default: 'image-container'
                },
                owner: {
                    type: Object,
                    default: function () {
                        return null;
                    }
                },
            },
            template: '<div  :class="div_class">' +
                '<img v-on:click="imageClicked" :src="imageLink" :class="full_image_class">' +
                '</div>'
        };

        /*
        Book editing interface
         */
        //BookEditInterface
        this.BookEditInterface = {

            data: function () {
                return {
                    lar: redFish.lastActionResult
                }
            },
            methods: {
                getActions: function () {
                    return ['book_edit', 'book_delete'];
                },
                createMe: function () {
                    redFish.app.$data.book_form_data.authors = [this.author];
                    redFish.log('New page data:: ' + JSON.stringify(redFish.app.$data.book_form_data));
                    let co = {
                        title: redFish.t('Create book'),
                        component_name: 'book-edit-form',
                    };
                    redFish.showInModal(co);
                    redFish.log('Create book!!!');
                },
                editMe: function () {
                    if (redFish.pageData.bookData) {
                        redFish.app.$data.book_form_data = redFish.pageData.bookData;
                    }
                    let co = {
                        title: redFish.t('Edt book'),
                        component_name: 'book-edit-form',
                    };
                    redFish.showInModal(co);
                    redFish.log('Edit book!!!');
                },
                openDeleteDialog: function () {
                    redFish.log('Book delete dialog!');
                    redFish.aimURL = '/books';
                    redFish.app.$data.hidden_form_data.action = 'book_delete';
                    redFish.app.$data.hidden_form_data.data = [{name: 'book_id', value: this.book.id}]
                    let co = {
                        title: redFish.t('Do you really want to delete book "%n" ?', {'%n': this.book.title}),
                        component_name: 'hidden-form'
                    };
                    redFish.showInModal(co);
                },
            },
            mounted: function () {
                let that = this;
                this.$nextTick(function () {
                    redFish.log('Book edit interface mounted function!!! actions:: ' + JSON.stringify(this.lar.actions));
                    if (_.indexOf(this.getActions(), String(this.lar.action)) >= 0 && this.lar.success === false) {
                        if (this.lar.action === 'book_edit') {
                            this.editMe();
                        }
                    }
                });
            },
            props: ['user', 'mod', 'book', 'author'],
            template: '<form><div v-if="user.is_authenticated" class="input-group input-group-sm" role="group">' +
                '<div class="btn-group btn-group-sm" role="group" aria-label="First group">' +
                '<button v-if="mod==2" v-on:click="editMe" type="button" class="btn btn-secondary book_edit_btn">' +
                '<svg xmlns="http://www.w3.org/2000/svg" width="16" height="20" fill="currentColor" class="bi bi-pen-fill" viewBox="0 0 16 16">\n' +
                '  <path d="M13.498.795l.149-.149a1.207 1.207 0 1 1 1.707 1.708l-.149.148a1.5 1.5 0 0 1-.059 2.059L4.854 14.854a.5.5 0 0 1-.233.131l-4 1a.5.5 0 0 1-.606-.606l1-4a.5.5 0 0 1 .131-.232l9.642-9.642a.5.5 0 0 0-.642.056L6.854 4.854a.5.5 0 1 1-.708-.708L9.44.854A1.5 1.5 0 0 1 11.5.796a1.5 1.5 0 0 1 1.998-.001z"/>\n' +
                '</svg>' +
                '</button>' +
                '<button v-if="mod==1" v-on:click="createMe" type="button" class="btn btn-secondary book_create_btn">' +
                '<svg xmlns="http://www.w3.org/2000/svg" width="16" height="20" fill="currentColor" class="bi bi-plus-lg" viewBox="0 0 16 16">' +
                '<path d="M8 0a1 1 0 0 1 1 1v6h6a1 1 0 1 1 0 2H9v6a1 1 0 1 1-2 0V9H1a1 1 0 0 1 0-2h6V1a1 1 0 0 1 1-1z"/>' +
                '</svg>' +
                '</button>' +
                '<button v-if="mod==2"  v-on:click="openDeleteDialog" type="button" class="btn btn-danger book_delete_btn">' +
                '<svg xmlns="http://www.w3.org/2000/svg" width="16" height="20" fill="currentColor" class="bi bi-x" viewBox="0 0 16 16">\n' +
                '  <path d="M4.646 4.646a.5.5 0 0 1 .708 0L8 7.293l2.646-2.647a.5.5 0 0 1 .708.708L8.707 8l2.647 2.646a.5.5 0 0 1-.708.708L8 8.707l-2.646 2.647a.5.5 0 0 1-.708-.708L7.293 8 4.646 5.354a.5.5 0 0 1 0-.708z"/>\n' +
                '</svg>' +
                '</button>' +
                '</div>' +
                '</div></form>'
        };

        //Book edit form
        this.BookEditForm = {
            data: function () {
                return {
                    //Language vars deleteImageLabel
                    idLabel: redFish.t('ID'),
                    aliasLabel: redFish.t('Alias'),
                    deleteImageLabel: redFish.t('Delete'),
                    editorLabel: redFish.t('HTML'),
                    authorsLabel: redFish.t('Authors'),
                    titleLabel: redFish.t('Title'),
                    descriptionLabel: redFish.t('Description'),
                    keywordsLabel: redFish.t('Keywords'),
                    orderLabel: redFish.t('Order'),
                    imageFileLabel: redFish.t('Cover'),
                    sendButtonLabel: redFish.t('Send'),
                    //Request vars
                    user: redFish.currentUser,
                    pd: redFish.app.$data.book_form_data,
                    csrf_token: redFish.csrftoken,
                    c_url: redFish.currentURL,
                    lar: redFish.lastActionResult,
                    //Wysiwyg Editor
                    editorOption: redFish.quillEditorOptions
                }
            },
            methods: {},
            props: {},
            computed: {
                imageLink: function () {
                    if (_.has(this.pd, 'image_link')) {
                        return this.pd.image_link;
                    } else {
                        return '';
                    }
                }
            },
            template: '<form method="post" :action="c_url" enctype="multipart/form-data">' +
                '<simple-message v-if = "lar.action == \'author_edit\'" v-bind:lar = "lar"></simple-message>' +
                '<div class="mb-3">' +
                '<div><span>{{ authorsLabel }}:</span><span v-for="author in pd.authors" :key = "author.alias"> {{ author.last_name}} {{ author.first_name}}, </span></div>' +
                '<input v-for="(author, index) in pd.authors" type="hidden" name="authors" :id="\'user-field-\' + index" :value="author.id" :key = "author.alias">' +
                '</div>' +
                '<div class="input-group mb-3">' +
                '<div class="input-group-text">{{ idLabel }}:{{ pd.id }} | {{ aliasLabel }}</div>' +
                '<input type="text" name="alias" class="form-control" id="alias-str" v-model="pd.alias">' +
                '</div>' +
                '<div class="input-group mb-3">' +
                '<div class="input-group-text">{{ titleLabel }}</div>' +
                '<input type="text" name="title" class="form-control" id="title-str" v-model="pd.title">' +
                '</div>' +
                '<div class="input-group mb-3">' +
                '<div class="input-group-text">{{ orderLabel }}</div>' +
                '<input type="number" name="order" class="form-control" id="order-str" v-model="pd.order">' +
                '</div>' +
                '<div class="input-group mb-3">' +
                '<div class="input-group-text">{{ editorLabel }}</div>' +
                '<input type="checkbox" name="editor" class="form-control" id="stared-checkbox" true-value="1" false-value="0" v-model="pd.editor" :value="pd.editor">' +
                '</div>' +
                '<div class="mb-3">' +
                '<quill-editor v-if = "!pd.editor || pd.editor==0" ref="myQuillEditor" v-model="pd.about" :options="editorOption" />' +
                '<textarea v-if = "pd.editor==1" name="about" class="form-control" id="about_area" v-model="pd.about" rows="10"></textarea>' +
                '</div>' +
                '<div class="row form-image-area pt-3 pb-3 mt-3 mb-3 mr-1 ml-1">' +
                '<div v-if="imageLink" class="col-sm-4 pr-0">' +
                '<img :src="imageLink" class="card-img-top" alt="...">' +
                '</div>' +
                '<div class="col-sm-8">' +
                '<div class="input-group mt-2">' +
                '<div class="input-group-text">{{ imageFileLabel }}</div>' +
                '<input class="form-control" name="image" type="file">' +
                '</div>' +
                '<div v-if="imageLink" class="input-group mt-4">' +
                '<div class="input-group-text">{{ deleteImageLabel }}</div>' +
                '<input type="checkbox" name="is_need_to_delete_image" class="form-control" id="is_need_to_delete_image-checkbox" true-value="1" false-value="0">' +
                '</div>' +
                '</div>' +
                '</div>' +
                '<div class="input-group mb-3">' +
                '<div class="input-group-text">{{descriptionLabel}}</div>' +
                '<textarea name="description" class="form-control" id="description_area" v-model="pd.description" rows="3"></textarea>' +
                '</div>' +
                '<div class="input-group mb-3">' +
                '<div class="input-group-text">{{ keywordsLabel }}</div>' +
                '<input type="text" name="keywords" class="form-control" id="keywords-str" v-model="pd.keywords">' +
                '</div>' +
                '<input type="hidden" name="csrfmiddlewaretoken" :value="csrf_token">' +
                '<input type="hidden" name="about" :value="pd.about">' +
                '<input type="hidden" name="id" :value="pd.id">' +
                '<input type="hidden" name="action" value="book_edit">' +
                '<button type="submit" class="btn btn-primary send-auth-request-btn float-right">{{ sendButtonLabel }}</button>' +
                '</form>'
        };

        //TextListInterface
        this.TextListInterface = {
            data: function () {
                return {
                    readLabel: redFish.t('Read'),
                    addTextLabel: redFish.t('Add text'),
                    chosenText: null
                }
            },
            methods: {
                goToText: function (alias) {
                    let url = '/book/' + this.book.alias + '/' + alias + '/1';
                    redFish.log('Going to text with url:: ' + url);
                    window.location.href = url;
                },
                deleteText: function (id, order_in_book) {
                    redFish.log('Deleting text with id::' + id);
                    this.texts = _.reject(this.texts, function (text) {
                        return text.id === id && text.order_in_book === order_in_book;
                    });
                    this.recountAllPositions();
                    this.sinchData();
                },
                countLastPosition: function () {
                    return this.texts.length + 1;
                },
                recountAllPositions: function () {
                    let index = 1;
                    _.each(this.texts, function (text) {
                        text.order_in_book = index;
                        index++;
                    });
                },
                resortList: function (event, ui) {
                    let index = 1;
                    let that = this;
                    let sorted = $(this.$refs.sortable).sortable("toArray", {'attribute': 'data-id'});
                    redFish.log('Books list resorting result array:: ' + JSON.stringify(sorted));
                    let ra = []
                    _.each(sorted, function (id) {
                        let text = _.find(that.texts, function (text) {
                            return String(text.un_id) === String(id);
                        });
                        text.order_in_book = index;
                        redFish.log('Changed text:: ' + JSON.stringify(text));
                        index++;
                    });
                    this.$forceUpdate();
                    redFish.log('Books list resorting:: ' + JSON.stringify(that.texts));
                    this.sinchData();
                },
                getUniqueId: function (text) {
                    text['un_id'] = String(text.id) + String(text.order_in_book);
                    return text['un_id'];
                },
                sinchData: function () {
                    let data = {
                        book: this.book,
                        texts: this.texts
                    }
                    redFish.sinch('book_text_list', data, this);
                },
                HTTP_response: function (resp) {
                    redFish.log('TextListInterface response::' + JSON.stringify(resp));
                },
                HTTP_error: function (error) {
                    redFish.log('TextListInterface error::' + JSON.stringify(error));
                },
            },
            computed: {
                free_texts: function () {
                    let result = [];
                    let that = this;
                    let at = this.all_texts;
                    let it = that.texts;
                    _.each(at, function (el) {
                        let ct = _.find(it, function (tt) {
                            return tt.id === el.id;
                        });
                        if (!ct) {
                            result.push(el);
                        }
                    });
                    redFish.log('Free texts list:: ' + JSON.stringify(result));
                    return result;
                }
            },
            mounted: function () {
                redFish.log('Included texts list:: ' + JSON.stringify(this.texts));
                redFish.log('Available texts list:: ' + JSON.stringify(this.all_texts));
                let that = this;
                $(this.$refs.sortable).sortable({
                    update: function (e, ui) {
                        that.resortList(e, ui);
                    }
                });
                $(this.$refs.sortable).disableSelection();
            },
            watch: {
                chosenText: function (newText, oldText) {
                    if (newText) {
                        redFish.log('Text is adding to book name::' + JSON.stringify(newText));
                        newText['order_in_book'] = this.countLastPosition()
                        this.texts.push(newText);
                        this.sinchData();
                    }
                }
            },
            props: ['texts', 'book', 'mod', 'all_texts'],
            template: '<div class="text-list-interface" ref="root">' +
                '<vue-single-select v-model="chosenText" :options="free_texts" ' +
                'option-key="id" ' +
                'option-label="name" ' +
                'max-height="500px"' +
                ':placeholder="addTextLabel"' +
                '></vue-single-select>' +
                '<ol class="list-group list-group-sm list-group text-list-interface-list" ref="sortable">' +
                '<li :data-id="getUniqueId(text)" v-for="text in texts" :key="text.key" class="list-group-item d-flex justify-content-between align-items-start books-list-item">' +
                '<div class="pr-2 text-order">{{ text.order_in_book }}</div>' +
                '<div v-html="text.title" :data-id="text.id" class="pr-2 text-title"></div>' +
                '<div class="ml-auto btn-group" role="group">' +
                '<button  v-on:click="goToText(text.alias)" type="button" class="btn btn-primary btn-secondary btn-sm ">{{readLabel}}</button>' +
                '<button v-on:click="deleteText(text.id, text.order_in_book)" type="button" class="btn btn-primary btn-danger btn-sm ">' +
                '<svg xmlns="http://www.w3.org/2000/svg" width="16" height="20" fill="currentColor" class="bi bi-x" viewBox="0 0 16 16">\n' +
                '<path d="M4.646 4.646a.5.5 0 0 1 .708 0L8 7.293l2.646-2.647a.5.5 0 0 1 .708.708L8.707 8l2.647 2.646a.5.5 0 0 1-.708.708L8 8.707l-2.646 2.647a.5.5 0 0 1-.708-.708L7.293 8 4.646 5.354a.5.5 0 0 1 0-.708z"/>\n' +
                '</svg>' +
                '</button>' +
                '</div>' +
                '</li>' +
                '</ol>' +
                '</div>'

        };

        //Search form
        this.SearchForm = {
            data: function () {
                return {
                    csrf_token: redFish.csrftoken,
                    lar: redFish.lastActionResult,
                }
            },
            methods: {
                onFocus: function (e) {
                    redFish.log('SearchForm on focus');
                    let that = this;
                    $(that.$refs.input).on('keyup', function (e) {
                        if (e.keyCode === 13) {
                            $(that.$refs.form).submit();
                        }
                    });
                },
                onBlur: function (e) {
                    let that = this;
                    redFish.log('SearchForm on blur');
                    $(that.$refs.input).off('keyup');
                }
            },
            props: {
                space: {
                    type: Number,
                    default: 0
                },
                act: {
                    type: String,
                    default: '/search'
                },
                placeholder: {
                    type: String,
                    default: 'Search',
                },
                btn_title: {
                    type: String,
                    default: 'Search',
                },
                field_name: {
                    type: String,
                    default: 'search_phrase'
                }
            },
            template: '<form ref="form" class="d-flex search-form mb-3 mb-lg-0" method="post" v-bind:action="act">' +
                '<div class="input-group input-group-sm">' +
                '<input v-on:blur="onBlur" v-on:focus="onFocus" ref="input" class="form-control search-input me-2" type="search" :name="field_name" :placeholder="placeholder" aria-label="Search">' +
                '<button class="btn btn-outline-light btn-sm" :title="btn_title" type="submit">' +
                '<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" fill="currentColor" class="bi bi-search" viewBox="0 0 16 16">' +
                '<path d="M11.742 10.344a6.5 6.5 0 1 0-1.397 1.398h-.001c.03.04.062.078.098.115l3.85 3.85a1 1 0 0 0 1.415-1.414l-3.85-3.85a1.007 1.007 0 0 0-.115-.1zM12 6.5a5.5 5.5 0 1 1-11 0 5.5 5.5 0 0 1 11 0z"/></svg>' +
                '</button>' +
                '</div>' +
                '<input type="hidden" name="csrfmiddlewaretoken" v-bind:value="csrf_token">' +
                '<input type="hidden" name="space" v-bind:value="space">' +
                '</form>'
        }

        //Footnote
        this.Footnote = {
            methods: {
                showNote: function (e) {
                    e.preventDefault();
                    e.stopPropagation();
                    let nSel = '#fa' + this.anchor;
                    let note = $(nSel);
                    if (note) {
                        let co = {
                            title: '',
                            component_name: '',
                            body: note.html()
                        };
                        redFish.showInModal(co);
                    }
                }
            },
            props: ['anchor'],
            template: '<sup><a v-on:click="showNote" href="/" class="footnote">({{ anchor }})</a></sup>'
        }

        //Download Interface
        this.DownloadInterface = {
            data: function () {
                return {
                    'epub_btn_settings': redFish.config.epub_btn,
                }
            },
            methods: {
                download_epub: function () {
                    let data = {
                        id: this.entity.id,
                        type: this.type
                    }
                    redFish.sinch('convert_epub', data, this);
                },
                getMvBody: function (link) {
                    return '<div class="download-body"><a href="' + link + '" download >' + redFish.t('Your download link:') + '</a></div>'
                },
                open_epub_download_window(link) {
                    redFish.log('Open download window with link ' + link);
                    let co = {
                        title: redFish.t('Download epub'),
                        body: this.getMvBody(link)
                    };
                    redFish.showInModal(co);
                },
                HTTP_response: function (resp) {
                    redFish.log('DownloadInterface response::' + JSON.stringify(resp));
                    this.open_epub_download_window(resp.data.link);
                },
                HTTP_error: function (error) {
                    redFish.log('DownloadInterface error::' + JSON.stringify(error));
                },
            },
            computed: {
                isEpubDownloadAllowed: function () {
                    if (this.type === 'Text' && this.epub_btn_settings.active_for_text) {
                        return true;
                    } else if (this.type === 'Book' && this.epub_btn_settings.active_for_book) {
                        return true;
                    }
                    return false;
                }
            },
            props: {
                type: {
                    type: String,
                    default: 'Text'
                },
                user: {
                    type: Object,
                    default: {}
                },
                entity: {
                    required: true,
                    type: Object,
                    default: {}
                },
                epub_btn_title:{
                    type: String,
                    default: 'Download epub'
                }
            },
            template: '<div class="dowload-btn-group btn-group">' +
                '<button v-if="isEpubDownloadAllowed" v-on:click="download_epub" class="btn btn-secondary btn-sm dowload_epub_btn" :title="epub_btn_title" type="button">' +
                '<svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" fill="currentColor" class="bi bi-file-arrow-down-fill" viewBox="0 0 16 16">\n' +
                '  <path d="M12 0H4a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h8a2 2 0 0 0 2-2V2a2 2 0 0 0-2-2zM8 5a.5.5 0 0 1 .5.5v3.793l1.146-1.147a.5.5 0 0 1 .708.708l-2 2a.5.5 0 0 1-.708 0l-2-2a.5.5 0 1 1 .708-.708L7.5 9.293V5.5A.5.5 0 0 1 8 5z"/>\n' +
                '</svg>' +
                'EPUB' +
                '</button>' +
                '</div>'
        }


        /*
        //Useful helpers
        */
        this.getCookie = function (name) {
            return Cookies.get(name);
        };
        //HTTP request
        this.sinch = function (action, d, actor) {
            redFish.requestActor = actor;
            let data = {};
            data['action'] = action;
            data['attrs'] = d;
            data = JSON.stringify(data);
            let rb = {
                method: 'post',
                url: '/ajax',
                data: data,
                headers: {
                    'X-CSRFToken': redFish.csrftoken
                }
            }
            redFish.log('Sending request::' + JSON.stringify(rb));
            axios(rb)
                .then(function (response) {
                    //redFish.log('We got response::' + JSON.stringify(response));
                    redFish.requestActor.HTTP_response(response.data);
                })
                .catch(function (error) {
                    redFish.requestActor.HTTP_error(error);
                    //redFish.log('We got error::' + JSON.stringify(error));
                });
        };
        //Show component in a modal window
        this.showInModal = function (co, noToggle) {
            let noToggleIt = noToggle || false;
            this.dropModalWindowContent()
            redFish.app.$data.mw_content.title = co.title;
            redFish.app.$data.mw_content.component_name = co.component_name;
            if (co.body) {
                redFish.app.$data.mw_content.body = co.body;
            }
            if (!noToggleIt) {
                redFish.currentModalWindow.toggle();
            }
        };
        //Drop modal window content
        this.dropModalWindowContent = function () {
            redFish.app.$data.mw_content = {
                title: '',
                component_name: '',
                body: '',
            }
        }
        ///Set waiting screen
        this.setWaitingScreen = function (noToggle) {
            noToggle = noToggle || false;
            redFish.app.$data.mw_content = null;
            if (!noToggle) {
                redFish.currentModalWindow.toggle();
            }
            redFish.log('Setting of waiting screen!!!');
        };
        this.hideModal = function () {
            redFish.currentModalWindow.hide();
        };
        //Translate message
        this.t = function (val, params) {
            let p = params || {};
            let str = this.dict[val] || val;
            $.each(p, function (key, val) {
                str = str.replace(key, val);
            });
            return str;
        };
        //Log something
        this.log = function (lab, val) {
            if (redFish.isDebugMod) {
                val = val || '';
                let label = val ? lab + '::: %s' : lab;
                console.log(label, val);
            }
        };
        //Get screen size
        this.getScreenSize = function () {
            let ww = Number($(window).width());
            let st = redFish.sxreenTresholds;
            let that = this;
            let res = 'xl';
            _.each(st, function (val, key) {
                if (Number(val) > ww) {
                    res = key;
                }
            });
            redFish.log('getScreenSize realSize:' + ww + ' threshold:' + res);
            return res;
        }

        return this;
    }
).call(redFish || {}, jQuery);
